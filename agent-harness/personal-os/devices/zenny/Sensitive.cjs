// Shared between the embedded Edge worker and the host disclosure adapters.
// Return only a category. Do not include a match, filename or exception.
function inspectDisclosure(name, data, classification = 'public') {
    const normalized = value => value.normalize('NFKC').replace(/[\u200b-\u200f\u2060\ufeff]/gu, '')
    const file = normalized(name)
    if (/(?:^|[\\/])(?:\.env(?:\..*)?|\.npmrc|\.netrc|\.git-credentials|credentials(?:\.json)?|id_(?:rsa|ed25519|ecdsa)|cookies(?:\.sqlite|\.txt)?)$|\.(?:pem|key|pfx|p12|kdbx)$/i.test(file))
        return 'BLOCKED'
    let text
    try {
        text = typeof data === 'string' ? data : new TextDecoder('utf-8', {fatal:true}).decode(data)
    } catch { return 'UNSUPPORTED' }
    const input = normalized(file + '\n' + text)
    if (/-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|\b(?:gh[opusr]_[a-zA-Z0-9]{24,}|github_pat_[a-zA-Z0-9_]{30,}|AKIA[A-Z0-9]{16}|sk-(?:proj-)?[a-zA-Z0-9_-]{20,}|xox[baprs]-[\w-]{12,})/.test(input) ||
        /\b(?:bearer|basic)\s+[a-z\d_./+=-]{12,}|\b(?:api[_-]?key|password|client[_-]?secret|access[_-]?token|refresh[_-]?token|aws_secret_access_key|sessionid)['"\s]*[:=]\s*['"]?[^'";,\s{}<>]{8,}/i.test(input) ||
        /\b[a-z]+:\/\/[^\s/:@]+:[^\s/@]+@/i.test(input))
        return 'BLOCKED'
    if (classification !== 'sensitive' &&
        /(?:^|\n)\s*(?:classification\s*:\s*)?(?:confidential|restricted|sensitive|mật)\s*(?:$|[:\r\n])|\b(?:ssn|passport|cccd|patient[-_ ]?id)\s*[:=#]\s*[\w-]{6,}/i.test(input))
        return 'BLOCKED'
    if (classification === 'public' &&
        /(?:^|\n)\s*(?:classification\s*:\s*)?(?:internal(?: use only)?|private|personal|nội bộ)\s*(?:$|[:\r\n])|\b[\w.+-]{1,64}@[\w.-]+\.[a-z]{2,}\b/i.test(input))
        return 'BLOCKED'
    if (input.includes('\0') || /\.(?:zip|gz|7z|rar|pdf|docx?|xlsx?|pptx?)$/i.test(file))
        return 'UNSUPPORTED'
    return 'CLEAN'
}
module.exports = inspectDisclosure
