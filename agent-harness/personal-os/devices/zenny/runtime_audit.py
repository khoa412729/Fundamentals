"""Inspect Windows runtime bindings without executing the EXE, Python or worker under review."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

# Windows PowerShell supports reflection-only loading. Inspect the exact pinned bytes,
# even if an installer swaps a file during the query. Never import modules from the app.
INSPECT = r"""
$ErrorActionPreference = 'Stop'
$source = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadToEnd()))
$item = Get-Item -LiteralPath $source
$bytes = [IO.File]::ReadAllBytes($source)
$sha = [Security.Cryptography.SHA256]::Create()
try { $pin = [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-', '').ToLowerInvariant() }
finally { $sha.Dispose() }
$assembly = [Reflection.Assembly]::ReflectionOnlyLoad($bytes)
$stream = $assembly.GetManifestResourceStream('diagnostics.pins')
$pins = @()
if ($null -ne $stream) {
    $reader = [IO.StreamReader]::new($stream)
    try { $pins = @($reader.ReadToEnd().Split(' ')) } finally { $reader.Dispose() }
}
$samePath = $predates = $unknown = 0
if ($item.Name -eq 'ZennyHarness.exe') {
    foreach ($p in Get-Process -Name ZennyHarness -ErrorAction SilentlyContinue) {
        try {
            if (!$p.Path) { $unknown++ }
            elseif ($p.Path -eq $item.FullName) {
                $samePath++
                if ($p.StartTime.ToUniversalTime() -lt $item.LastWriteTimeUtc) { $predates++ }
            }
        } catch { $unknown++ }
    }
}
@{ sha256=$pin; version=$assembly.GetName().Version.ToString(3); pins=$pins;
   samePath=$samePath; predatesFile=$predates; inaccessible=$unknown } | ConvertTo-Json -Compress
"""


def powershell(script, data=b""):
    if os.name != "nt":
        raise OSError("requires Windows")
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    result = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command", script],
                            cwd=shell.parent, input=data,
                            capture_output=True, check=True, timeout=45)
    return json.loads(result.stdout)


def metadata(image):
    return powershell(INSPECT, base64.b64encode(str(image).encode()))


def regular(path, directory=False):
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("absolute path required")
    if os.name == "nt" and (not re.fullmatch("[a-zA-Z]:", path.drive) or ":" in str(path)[2:]):
        raise ValueError("local paths only")
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("indirect file")
    if not (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode):
        raise ValueError("ordinary file required")


def unique(items):
    table = dict(items)
    if len(items) != len(table):
        raise ValueError("duplicate field")
    return table


def verify_manifest(data, check):
    pins = json.loads(data, object_pairs_hook=unique)["pins"]
    if not isinstance(pins, dict) or not pins:
        raise ValueError("missing dependency pins")
    matched = 0
    for name, pin in pins.items():
        if not isinstance(pin, str) or not re.fullmatch("[a-fA-F0-9]{64}", pin):
            raise ValueError("invalid dependency pin")
        path = Path(name)
        regular(path)
        matched += check(path, pin.lower()) == "MATCH"
    return {"total": len(pins), "matched": matched}


def bindings(image, expected, version, check):
    regular(image)
    meta = metadata(image)
    pins = meta["pins"]
    if meta["sha256"] != expected or check(image, expected) != "MATCH":
        raise ValueError("image changed")
    if not isinstance(pins, list) or any(not re.fullmatch("[a-f0-9]{64}", p) for p in pins):
        raise ValueError("invalid binding")
    result = dict(status="CONFLICT", version=meta["version"], versionMatch=meta["version"] == version,
                  profile={0:"STANDALONE", 3:"LEGACY", 5:"INTEGRATED", 6:"DEDICATED"}.get(len(pins), "UNKNOWN"))
    if image.name == "ZennyHarness.exe":
        result["process"] = dict(samePath=meta["samePath"], predatesFile=meta["predatesFile"],
                                 inaccessible=meta["inaccessible"], loadedBytes="UNVERIFIED")
    if not result["versionMatch"] or len(pins) not in (3, 5, 6):
        return result
    root = image.parent
    runtime = root.parent / ("ZennyHarness.Worker-" + pins[5] if len(pins) == 6 else "ZennyUniversalAgent")
    config = root / "python.path"
    regular(config)
    text = config.read_text(encoding="utf-8-sig").strip()
    result["interpreterPath"] = hashlib.sha256(text.encode()).hexdigest() == pins[0]
    if not result["interpreterPath"]:
        return result
    interpreter = Path(text)
    regular(interpreter)
    result["interpreter"] = check(interpreter, pins[1])
    if result["interpreter"] != "MATCH":
        return result
    files = ("agent.py",) if len(pins) == 3 else ("manifest.json", "child-manifest.json", "child_backend.py")
    consistent = True
    for name, expected_file in zip(files, pins[2:]):
        path = runtime / name
        regular(path)
        data = path.read_bytes()
        result[name] = hashlib.sha256(data).hexdigest() == expected_file
        if not result[name]:
            consistent = False
            continue  # A changed manifest is never a source of paths.
        if name.endswith(".json"):
            report = result[name + "Files"] = verify_manifest(data, check)
            if report["total"] != report["matched"]:
                consistent = False
    if consistent:
        result["status"] = "MATCH"
    return result


# Join only in PowerShell. Return neither addresses nor interface identifiers.
NETWORK = r"""
function Measure-Network($interfaces, $routes, $dns, $doh) {
    $counts = @{connected=0; withDefaultRoute=0; withDns=0; defaultWithDns=0;
                defaultWithForwarding=0; resolverEntries=0; dohTemplate=0;
                automaticUpgrade=0; automaticWithoutFallback=0}
    $seen = @{}
    foreach ($nic in $interfaces) {
        if ($nic.ConnectionState -ne 'Connected') { continue }
        $index = $nic.InterfaceIndex
        if ($null -eq $index -or $seen.ContainsKey($index)) { throw 'invalid interface' }
        $seen[$index] = $true
        $counts.connected++
        $default = @($routes | Where-Object { $_.InterfaceIndex -eq $index }).Count -gt 0
        if ($default) {
            $counts.withDefaultRoute++
            if ($nic.Forwarding -eq 'Enabled') { $counts.defaultWithForwarding++ }
        }
        $servers = @($dns | Where-Object { $_.InterfaceIndex -eq $index } |
                         ForEach-Object { $_.ServerAddresses } | Where-Object { $_ })
        if ($servers.Count -gt 0) {
            $counts.withDns++
            if ($default) { $counts.defaultWithDns++ }
        }
        foreach ($server in $servers) {
            $counts.resolverEntries++
            $row = @($doh | Where-Object { $_.ServerAddress -eq $server -and $_.DohTemplate })
            if ($row.Count -ne 1) { continue }
            $counts.dohTemplate++
            if ($row[0].AutoUpgrade -eq $true) {
                $counts.automaticUpgrade++
                if ($row[0].AllowFallbackToUdp -eq $false) { $counts.automaticWithoutFallback++ }
            }
        }
    }
    if ($null -eq $doh) {
        foreach ($key in 'dohTemplate','automaticUpgrade','automaticWithoutFallback') { $counts[$key]='UNKNOWN' }
    }
    $counts
}
function Read-Network($family, $prefix) {
    $interfaces = @(Get-NetIPInterface -AddressFamily $family -PolicyStore ActiveStore)
    $routes = @(Get-NetRoute -AddressFamily $family -PolicyStore ActiveStore |
                Where-Object { $_.DestinationPrefix -eq $prefix -and $_.State -ne 'Dead' })
    $dns = @(Get-DnsClientServerAddress -AddressFamily $family)
    $doh = $null
    try { $doh = @(Get-DnsClientDohServerAddress) } catch {}
    Measure-Network $interfaces $routes $dns $doh
}
"""

# Return only fixed labels and native state. No names, paths, exclusions, keys,
# process arguments, extension identifiers or browser profile reads.
POSTURE = NETWORK + r"""
$ErrorActionPreference = 'Stop'
$WarningPreference = 'SilentlyContinue'
$ProgressPreference = 'SilentlyContinue'
function Read-Signal([scriptblock] $Read) {
    try {
        $v = & $Read
        if ($null -ne $v) { return $v }
    } catch {}
    return 'UNKNOWN'
}
$signals = [ordered]@{}
$signals.build = [Environment]::OSVersion.Version.Build
$signals.defender = Read-Signal {
    Get-MpComputerStatus | Select-Object AntivirusEnabled,RealTimeProtectionEnabled,
        AMServiceEnabled,IsTamperProtected,AntivirusSignatureAge
}
$signals.controlledFolderAccess = Read-Signal { (Get-MpPreference).EnableControlledFolderAccess }
$signals.firewall = Read-Signal {
    Get-NetFirewallProfile -PolicyStore ActiveStore |
        Select-Object Name,Enabled,DefaultInboundAction,DefaultOutboundAction
}
$signals.ipv4 = Read-Signal { Read-Network IPv4 '0.0.0.0/0' }
$signals.ipv6 = Read-Signal { Read-Network IPv6 '::/0' }
$signals.connectionProfiles = Read-Signal {
    $counts = @{ Private=0; Public=0; DomainAuthenticated=0; other=0 }
    Get-NetConnectionProfile | ForEach-Object {
        $key = [string]$_.NetworkCategory
        if ($counts.ContainsKey($key)) { $counts[$key]++ } else { $counts.other++ }
    }
    $counts
}
$signals.activeStoreInboundAllow = Read-Signal {
    $counts = @{ enabled=0; anyProfile=0; includesPublic=0; publicOnly=0 }
    Get-NetFirewallRule -PolicyStore ActiveStore -Direction Inbound -Enabled True -Action Allow |
        ForEach-Object {
            $counts.enabled++
            $profile = [string]$_.Profile
            if ($profile -eq 'Any') { $counts.anyProfile++ }
            if ($profile -eq 'Any' -or $profile -match 'Public') { $counts.includesPublic++ }
            if ($profile -eq 'Public') { $counts.publicOnly++ }
        }
    $counts
}
$signals.localPolicyInboundAllow = Read-Signal {
    $counts = @{ enabled=0; includesPublic=0; anyRemote=0; publicAnyRemote=0; publicAnyRemoteNoAppService=0 }
    foreach ($rule in (New-Object -ComObject HNetCfg.FwPolicy2).Rules) {
        if (!$rule.Enabled -or $rule.Direction -ne 1 -or $rule.Action -ne 1) { continue }
        $counts.enabled++
        $public = [bool]($rule.Profiles -band 4)
        if ($public) { $counts.includesPublic++ }
        if ($rule.RemoteAddresses -ne '*') { continue }
        $counts.anyRemote++
        if (!$public) { continue }
        $counts.publicAnyRemote++
        if (!$rule.ApplicationName -and !$rule.ServiceName) { $counts.publicAnyRemoteNoAppService++ }
    }
    $counts
}
$signals.systemDriveProtection = Read-Signal {
    $filter = "DriveLetter='$env:SystemDrive'"
    $ns = 'root/CIMV2/Security/MicrosoftVolumeEncryption'
    (Get-CimInstance -Namespace $ns -ClassName Win32_EncryptableVolume -Filter $filter -Property ProtectionStatus).ProtectionStatus
}
# Keep OS hints separate from authoritative queries, including when access is denied.
$signals.shellBitLockerCode = Read-Signal {
    $volume = (New-Object -ComObject Shell.Application).Namespace(17).ParseName($env:SystemDrive)
    $value = $volume.ExtendedProperty('System.Volume.BitLockerProtection')
    if ($null -ne $value -and "$value" -match '^[0-9]+$') { [int]$value }
}
$signals.secureBoot = Read-Signal { Confirm-SecureBootUEFI }
$signals.secureBootOsState = Read-Signal {
    $path = 'HKLM:\SYSTEM\CurrentControlSet\Control\SecureBoot\State'
    $value = Get-ItemPropertyValue -LiteralPath $path -Name UEFISecureBootEnabled
    if ("$value" -in '0','1') { [bool][int]$value }
}
$signals.defenderActive = Read-Signal {
    $threats = @(Get-CimInstance -Namespace root/Microsoft/Windows/Defender -ClassName MSFT_MpThreat -Property IsActive)
    if (@($threats | Where-Object { $null -eq $_.IsActive }).Count) { throw 'incomplete status' }
    @($threats | Where-Object { $_.IsActive -eq $true }).Count
}
$signals.latestReportedHotfixDay = Read-Signal {
    $latest = Get-HotFix | Where-Object InstalledOn | Sort-Object InstalledOn -Descending |
              Select-Object -First 1 -ExpandProperty InstalledOn
    $latest.ToString('yyyy-MM-dd')
}
$signals.updateService = Read-Signal { (Get-Service -Name wuauserv).Status.ToString() }
$signals.forcedExtensionPolicyEntries = @{}
foreach ($browser in 'Google\Chrome','Microsoft\Edge') {
    foreach ($hive in 'HKLM','HKCU') {
        $key = $browser.Split('\')[-1] + '_' + $hive
        $signals.forcedExtensionPolicyEntries[$key] = Read-Signal {
            $path = $hive + ':\SOFTWARE\Policies\' + $browser + '\ExtensionInstallForcelist'
            if (Test-Path -LiteralPath $path) { (Get-Item -LiteralPath $path).ValueCount }
            else { 0 }
        }
    }
}
$signals.activeExtensionGrants = 'UNVERIFIED'
$signals | ConvertTo-Json -Compress -Depth 4
"""


def posture():
    try:
        return powershell(POSTURE)
    except (OSError, ValueError, subprocess.SubprocessError):
        return "UNKNOWN"
