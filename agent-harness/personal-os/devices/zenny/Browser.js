'use strict'
// One locally owned Edge instance. No debugger listener or personal profile.
const {spawn} = require('node:child_process')
const fs = require('node:fs')
const {createHash} = require('node:crypto')
const path = require('node:path')
const os = require('node:os')
const readline = require('node:readline')
const {once} = require('node:events')
const {setTimeout: delay} = require('node:timers/promises')
const {performance} = require('node:perf_hooks')

function connect(edge) {
    const tx = edge.stdio[3], rx = edge.stdio[4]
    const pending = new Map()
    let id = 0, buffer = '', closed = false
    function disconnect() {
        closed = true
        for (const pair of pending.values()) pair.reject(Error('DISCONNECTED'))
        pending.clear()
    }
    edge.on('exit', disconnect)
    edge.on('error', disconnect)
    tx.on('error', disconnect)
    rx.on('error', disconnect)
    rx.on('end', disconnect)
    rx.setEncoding('utf8')
    rx.on('data', chunk => {
        buffer += chunk
        let index
        while ((index = buffer.indexOf('\0')) !== -1) {
            const packet = JSON.parse(buffer.slice(0, index))
            buffer = buffer.slice(index + 1)
            if (packet.method === 'Fetch.requestPaused' && call.paused)
                call.paused(packet.sessionId, packet.params)
            const pair = pending.get(packet.id)
            if (!pair) continue
            pending.delete(packet.id)
            if (packet.error) pair.reject(Error('PROTOCOL_ERROR'))
            else pair.resolve(packet.result)
        }
    })
    const call = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
        if (closed) return reject(Error('DISCONNECTED'))
        pending.set(++id, {resolve, reject})
        tx.write(JSON.stringify({id, method, params, sessionId}) + '\0')
    })
    return call
}

// Runs in a fresh isolated JS world. No page-provided operations or scripts.
function page(op, step, url) {
    if (location.href !== url) return 'PAGE_CHANGED'
    const query = s => {
        const nodes = document.querySelectorAll(s)
        return nodes.length === 1 ? nodes[0] : null
    }
    function witness() {
        const node = query(step.verify)
        return !!node && node.textContent === step.equals
    }
    if (op === 'check' || op === 'wait') {
        // One CDP round trip even when a page replaces the entire subtree.
        // CSS layout and history changes need a fallback without DOM mutations.
        const {waitMs = 10000} = step
        const end = performance.now() + waitMs
        function sample() {
            if (location.href !== url) return 'PAGE_CHANGED'
            if (op === 'check') {
                if (step.detectDuplicates === true &&
                    Array.from(document.querySelectorAll(step.verify)).filter(n => n.textContent === step.equals).length > 1)
                    return 'DUPLICATE_WITNESS'
                if (witness()) return 'VERIFIED'
            } else {
                const node = query(step.selector)
                if (node && !node.matches(':disabled') && node.getClientRects().length)
                    return 'VERIFIED'
            }
            return performance.now() >= end ? 'TIMEOUT' : 'PENDING'
        }
        const first = sample()
        if (first !== 'PENDING') return first
        return new Promise(resolve => {
            let timer
            const observer = new MutationObserver(update)
            function update() {
                clearTimeout(timer)
                const state = sample()
                if (state === 'PENDING') {
                    timer = setTimeout(update, Math.min(100, end - performance.now()))
                } else {
                    observer.disconnect()
                    resolve(state)
                }
            }
            observer.observe(document, {subtree:true, childList:true, attributes:true, characterData:true})
            update()
        })
    }
    if (op === 'click') {
        if (document.querySelectorAll(step.verify).length > 1) return 'NO_UNIQUE_WITNESS'
        if (witness()) return 'ALREADY_MATCHES'
        if ('expected' in step) {
            const prior = query(step.verify)
            if (!prior || prior.textContent !== step.expected) return 'STALE'
        }
    }
    function describe(element) {
        return {
            tag:element.localName, enabled:!element.matches(':disabled'),
            visible:element.getClientRects().length > 0,
            checked:element.matches('input[type=checkbox],input[type=radio]') ? element.checked : null
        }
    }
    if (op === 'snapshot') {
        const {selector = 'input:not([type=hidden]),button,textarea,select,a[href],output,[role],[contenteditable]', limit = 25} = step
        const nodes = document.querySelectorAll(selector)
        const controls = []
        for (let i = 0; i < Math.min(limit, nodes.length); i++) {
            const node = nodes[i]
            // Avoid unstable positional targets and never serialize form values,
            // page text or link destinations. IDs are untrusted page metadata.
            const id = node.id && node.id.length <= 80 ? '#' + CSS.escape(node.id) : null
            controls.push({...describe(node),
                type:node instanceof HTMLInputElement ? node.type : null,
                selector:id && query(id) === node ? id : null})
        }
        return {status:'OBSERVED', controls, truncated:nodes.length > limit}
    }
    const element = query(step.selector)
    if (!element) return 'NO_UNIQUE_TARGET'
    if (op === 'upload') {
        if (!(element instanceof HTMLInputElement) || element.type !== 'file' ||
            element.multiple || element.webkitdirectory || !crypto.subtle) return 'UNSUPPORTED'
        if (element.matches(':disabled')) return 'DISABLED'
        return element.files.length ? 'STALE' : element
    }
    if (op === 'scroll') {
        // Hit testing includes nested clipping and overlapping page elements.
        // This verifies a center point, not visibility of the entire box.
        function center() {
            const rect = element.getBoundingClientRect()
            if (!(rect.width > 0 && rect.height > 0)) return null
            const x = rect.left + rect.width / 2, y = rect.top + rect.height / 2
            const hit = document.elementFromPoint(x, y)
            return hit && element.contains(hit) ? {x, y} : null
        }
        if (!element.getClientRects().length) return 'NOT_RENDERED'
        if (center()) return 'ALREADY_MATCHES'
        const focus = document.activeElement
        element.scrollIntoView({behavior:'instant', block:'center', inline:'center'})
        // Allow scroll handlers to run before rechecking document and identity.
        return new Promise(resolve => {
            const frame = requestAnimationFrame(() => {
                clearTimeout(timer)
                const point = center()
                if (location.href !== url || query(step.selector) !== element ||
                    document.activeElement !== focus || !point) resolve('RECONCILE')
                else resolve({status:'VERIFIED', ...point})
            })
            const timer = setTimeout(() => {
                cancelAnimationFrame(frame)
                resolve('RECONCILE')
            }, step.waitMs ?? 10000)
        })
    }
    if (op === 'inspect') return {status:'OBSERVED', ...describe(element)}
    if (element.matches(':disabled')) return 'DISABLED'
    if (op === 'toggle') {
        if (!element.matches('input[type=checkbox]')) return 'UNSUPPORTED'
        if (element.checked === step.checked) return 'ALREADY_MATCHES'
        if ('expected' in step && element.checked !== step.expected) return 'STALE'
        element.click()
        const fresh = query(step.selector)
        return fresh && fresh.checked === step.checked ? 'VERIFIED' : 'RECONCILE'
    }
    if (op === 'click') {
        if (typeof element.click !== 'function') return 'UNSUPPORTED'
        element.click()
        return 'DISPATCHED'
    }
    if (!(element instanceof HTMLInputElement || element instanceof HTMLTextAreaElement) ||
        element.type === 'password' || element.type === 'file') return 'UNSUPPORTED'
    if (element instanceof HTMLInputElement && ['checkbox','radio','button','submit','reset','image'].includes(element.type))
        return 'UNSUPPORTED'
    if (element.value === step.value) return 'ALREADY_MATCHES'
    if (element.readOnly) return 'READ_ONLY'
    if ('expected' in step && step.expected !== element.value) return 'STALE'
    element.value = step.value
    element.dispatchEvent(new Event('input', {bubbles:true}))
    element.dispatchEvent(new Event('change', {bubbles:true}))
    const fresh = query(step.selector)
    return fresh && fresh.value === step.value ? 'VERIFIED' : 'RECONCILE'
}

// Execute against the same isolated-world object, even if a change listener
// replaces the input. A failed readback cannot rule out a page-side upload.
async function verifyUpload(selector, url, expected) {
    const file = this.files?.[0]
    if (!file) return false
    const digest = await crypto.subtle.digest('SHA-256', await file.arrayBuffer())
    const hex = Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2,'0')).join('')
    const nodes = document.querySelectorAll(selector)
    return location.href === url && nodes.length === 1 && nodes[0] === this &&
        this.files.length === 1 && this.files[0] === file && hex === expected
}

async function session(call, input, browserPid, dir) {
    const {targetId} = await call('Target.createTarget', {url:'about:blank'})
    const {sessionId} = await call('Target.attachToTarget', {targetId, flatten:true})
    const send = (method, params) => call(method, params, sessionId)
    let url, loader
    async function evaluate(op, step) {
        const {frameTree} = await send('Page.getFrameTree')
        if (frameTree.frame.loaderId !== loader) return 'PAGE_CHANGED'
        const {executionContextId} = await send('Page.createIsolatedWorld',
            {frameId:frameTree.frame.id, worldName:'ZennyHarness'})
        if (frameTree.frame.loaderId !== (await send('Page.getFrameTree')).frameTree.frame.loaderId)
            return 'PAGE_CHANGED'
        const expression = '(' + page.toString() + ')(...' + JSON.stringify([op, step, url]) + ')'
        const response = await send('Runtime.evaluate', {expression, contextId:executionContextId,
                                                         awaitPromise:true, returnByValue:op !== 'upload'})
        if (response.exceptionDetails) throw Error('EVALUATION_FAILED')
        return response.result.objectId ? {objectId:response.result.objectId} : response.result.value
    }
    async function waitFor(check, ms) {
        const end = performance.now() + ms
        let pause = 1
        for (;;) {
            const state = await check()
            if (state !== 'PENDING') return state
            const left = end - performance.now()
            if (left <= 0) return 'TIMEOUT'
            await delay(Math.min(left, pause))
            pause = Math.min(50, pause * 2)
        }
    }

    function absoluteFile(target) {
        if (typeof target !== 'string' || !path.isAbsolute(target)) return false
        if (process.platform !== 'win32') return true
        // Drive-rooted or UNC, without device namespaces or alternate streams.
        const name = target.replaceAll('/', '\\')
        return /^(?:[a-z]:\\|\\\\[^?.\\][^\\]*\\[^\\]+\\)/i.test(name) && !name.slice(2).includes(':')
    }
    async function bound() {
        const {frameTree:{frame}} = await send('Page.getFrameTree')
        return frame.loaderId === loader && frame.url + (frame.urlFragment || '') === url
    }
    async function upload(step) {
        const {selector, source, sha256} = step
        if (typeof selector !== 'string' || !absoluteFile(source) ||
            typeof sha256 !== 'string' || !/^[0-9a-f]{64}$/.test(sha256)) return 'INVALID_REQUEST'
        if (!fs.statSync(source).isFile()) return 'INVALID_REQUEST'
        // Pin the exact bytes in this disposable session. The page can read
        // them immediately on selection, even without a separate submit step.
        const bytes = fs.readFileSync(source)
        if (createHash('sha256').update(bytes).digest('hex') !== sha256) return 'STALE'
        if (unsafe(path.basename(source), bytes, step)) return 'BLOCKED'
        const staged = path.join(fs.mkdtempSync(path.join(dir, 'attach-')), path.basename(source))
        fs.writeFileSync(staged, bytes, {flag:'wx'})
        const element = await evaluate('upload', {selector})
        if (!element.objectId) return element
        const {objectId} = element
        try {
            if (!await bound()) return 'PAGE_CHANGED'
            await send('DOM.setFileInputFiles', {objectId, files:[staged]})
            const response = await send('Runtime.callFunctionOn', {objectId,
                functionDeclaration:verifyUpload.toString(), awaitPromise:true, returnByValue:true,
                arguments:[selector, url, sha256].map(value => ({value}))})
            if (response.result.value !== true || !await bound()) return 'RECONCILE'
            return {status:'VERIFIED', bytes:bytes.length, sha256}
        } catch { return 'RECONCILE' }
        finally { await send('Runtime.releaseObject', {objectId}).catch(()=>{}) }
    }

    async function pdf(target) {
        if (!absoluteFile(target) || path.extname(target).toLowerCase() !== '.pdf') return 'INVALID_REQUEST'
        if (!await bound()) return 'PAGE_CHANGED'
        const {data} = await send('Page.printToPDF', {printBackground:true})
        // beforeprint/afterprint handlers can navigate during printing.
        if (!await bound()) return 'PAGE_CHANGED'
        const bytes = Buffer.from(data, 'base64')
        if (!bytes.subarray(0, 5).equals(Buffer.from('%PDF-')) ||
            !bytes.subarray(-32).toString('ascii').trimEnd().endsWith('%%EOF')) return 'UNVERIFIED'
        try {
            fs.writeFileSync(target, bytes, {flag:'wx'})
            const stored = fs.readFileSync(target)
            if (!stored.equals(bytes)) return 'RECONCILE'
            return {status:'VERIFIED', bytes:stored.length, browserPid,
                sha256:createHash('sha256').update(stored).digest('hex')}
        } catch (error) {
            return error.code === 'EEXIST' ? 'TARGET_EXISTS' : 'RECONCILE'
        }
    }

    // Generic jobs can carry reviewed binary files or personal text. In
    // single-task mode require inspectable public text unless the pinned
    // step explicitly identifies a narrower audience or an opaque format.
    const scoped = process.argv[1] === 'bound-task'
    function unsafe(name, data, step) {
        const kind = scoped ? (step.classification ?? 'public') : 'sensitive'
        if (!['public','internal','personal','sensitive'].includes(kind)) return true
        const verdict = inspectDisclosure(name, data, kind)
        return verdict === 'BLOCKED' || (scoped && verdict === 'UNSUPPORTED' && step.opaque !== true)
    }
    async function run(step) {
        const {op, waitMs = 10000} = step
        if (!Number.isFinite(waitMs) || waitMs < 0) return 'INVALID_REQUEST'
        if (op === 'open') {
            url = null
            if (typeof step.url !== 'string') return 'INVALID_REQUEST'
            const destination = new URL(step.url)
            const expected = step.finalUrl ? new URL(step.finalUrl).href : destination.href
            const nav = await send('Page.navigate', {url:destination.href})
            if (nav.errorText || nav.isDownload) return 'NAVIGATION_FAILED'
            return waitFor(async () => {
                const {frameTree:{frame}} = await send('Page.getFrameTree')
                if (nav.loaderId && frame.loaderId !== nav.loaderId) return 'PENDING'
                if (frame.url + (frame.urlFragment || '') !== expected) return 'PENDING'
                const {result} = await send('Runtime.evaluate', {
                    expression:'document.readyState', returnByValue:true})
                if (result.value !== 'complete') return 'PENDING'
                loader = frame.loaderId
                url = expected
                return 'VERIFIED'
            }, waitMs)
        }
        if (!url) return 'OPEN_REQUIRED'
        if (op === 'pdf') return pdf(step.target)
        if (op === 'upload') return upload(step)
        if (op === 'snapshot') {
            const {limit = 25} = step
            if (!Number.isInteger(limit) || limit < 1 || limit > 100 ||
                ('selector' in step && typeof step.selector !== 'string')) return 'INVALID_REQUEST'
            return evaluate(op, step)
        }
        if (['inspect','wait'].includes(op) && typeof step.selector === 'string') return evaluate(op, step)
        if (op === 'scroll' && typeof step.selector === 'string') {
            try { return await evaluate(op, step) } catch { return 'RECONCILE' }
        }
        if (op === 'toggle' && typeof step.selector === 'string' && typeof step.checked === 'boolean') {
            try { return await evaluate(op, step) } catch { return 'RECONCILE' }
        }
        if (op === 'fill' && typeof step.selector === 'string' && typeof step.value === 'string') {
            if (unsafe('', step.value, step)) return 'BLOCKED'
            try { return await evaluate('fill', step) }
            catch { return 'RECONCILE' }
        }
        if (!['click','check'].includes(op) || typeof step.verify !== 'string' ||
            typeof step.equals !== 'string') return 'INVALID_REQUEST'
        if (op === 'click') {
            if (typeof step.selector !== 'string') return 'INVALID_REQUEST'
            try {
                const state = await evaluate('click', step)
                if (state !== 'DISPATCHED') return state
                const result = await evaluate('check', step)
                return result === 'VERIFIED' ? result : 'RECONCILE'
            } catch { return 'RECONCILE' }
        }
        return evaluate('check', step)
    }
    if (process.argv[1] === 'bound-task') {
        // Only the launcher's pinned plan reaches this pipe. One exact page
        // receives the data. Redirects and other target URLs pause before I/O.
        const task = JSON.parse((await input.next()).value)
        const dest = new URL(task.destination)
        if (dest.username || dest.password || dest.hash ||
            !(dest.protocol === 'https:' || (dest.protocol === 'http:' &&
                ['127.0.0.1', '[::1]'].includes(dest.hostname))) ||
            task.steps[0].op !== 'open' || new URL(task.steps[0].url).href !== dest.href ||
            'finalUrl' in task.steps[0] || task.steps.slice(1).some(step => step.op === 'open'))
            throw Error('DESTINATION_MISMATCH')

        // Reject before navigation, then re-check the precise bytes staged
        // for selection. A page may read those bytes immediately.
        if (unsafe('', dest.href, {})) throw Error('BLOCKED')
        for (const step of task.steps) {
            if (step.op === 'fill' && unsafe('', step.value, step)) throw Error('BLOCKED')
            if (step.op === 'upload') {
                const bytes = fs.readFileSync(step.source)
                if (createHash('sha256').update(bytes).digest('hex') !== step.sha256 ||
                    unsafe(path.basename(step.source), bytes, step)) throw Error('BLOCKED')
            }
        }
        let lost = false
        call.paused = (id, event) => {
            if (sessionId !== id) return
            const {requestId, request, redirectedRequestId} = event
            const allow = request.url === dest.href && !redirectedRequestId &&
                (request.method === 'GET' || request.method === 'POST')
            const action = allow ? send('Fetch.continueRequest', {requestId}) :
                send('Fetch.failRequest', {requestId, errorReason:'BlockedByClient'})
            action.catch(() => { lost = true })
        }
        await send('Network.setBypassServiceWorker', {bypass:true})
        await send('Fetch.enable', {patterns:[{urlPattern:'*', requestStage:'Request'}]})
        for (const step of task.steps) {
            if (lost || (step.op !== 'open' && (!await bound() || url !== dest.href)))
                throw Error('PAGE_CHANGED')
            const result = await run(step)
            if (!['VERIFIED', 'ALREADY_MATCHES'].includes(result?.status || result))
                throw Error('RECONCILE')
        }
        if (!lost && await bound()) process.stdout.write('VERIFIED\n')
        return
    }

    for await (const line of input) {
        if (line === 'stop') break
        // Bundle.Render sends this only after validating the PDF reply
        // and, for detached jobs, witnessing Edge on the target desktop.
        if (line === 'finish-pdf') return 'finish-pdf'
        // Private driver handshake, available after the blank target is attached.
        if (line === 'witness') {
            process.stdout.write(String(browserPid)+'\n')
            continue
        }
        const begin = performance.now(), results = []
        let status = 'INVALID_REQUEST'
        try {
            const steps = JSON.parse(line)
            if (Array.isArray(steps) && steps.length) {
                for (const step of steps) {
                    const start = performance.now()
                    try { status = await run(step) } catch { status = 'UNVERIFIED' }
                    const ms = Math.round(performance.now() - start)
                    if (status?.status === 'OBSERVED' || status?.status === 'VERIFIED') {
                        results.push({...status, ms})
                        status = 'VERIFIED'
                    } else results.push({status, ms})
                    if (!['VERIFIED','ALREADY_MATCHES'].includes(status)) break
                    status = 'VERIFIED'
                }
            }
        } catch {}
        process.stdout.write(JSON.stringify({status, results, ms:Math.round(performance.now()-begin)})+'\n')
    }
}

// Edge subprocesses and Windows scanners can briefly retain profile files.
// Retry the whole tree, with one bounded backoff across all locked entries.
const profileErrors = ['EBUSY','EPERM','EACCES','ENOTEMPTY','EMFILE','ENFILE']
async function removeProfile(dir) {
    for (let attempt = 0; ; ++attempt) {
        try {
            fs.rmSync(dir, {recursive:true, force:true})
            return
        } catch (error) {
            if (!profileErrors.includes(error.code) || attempt >= 11) throw error
            await delay(Math.min(800, 40 * 2 ** attempt))
        }
    }
}

async function main() {
    const binary = [process.env['ProgramFiles(x86)'], process.env.ProgramFiles]
        .filter(Boolean).map(p => path.join(p,'Microsoft/Edge/Application/msedge.exe')).find(p=>fs.existsSync(p))
    if (!binary) throw Error('EDGE_UNAVAILABLE')
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'ZennyBrowser-'))
    const scratch = fs.mkdtempSync(path.join(dir, 'temp-'))
    const input = readline.createInterface({input:process.stdin, crlfDelay:Infinity})
    const lines = input[Symbol.asyncIterator]()
    const edge = spawn(binary, ['--headless','--no-first-run','--no-default-browser-check',
        '--disable-background-networking','--user-data-dir='+dir,'--remote-debugging-pipe','about:blank'],
        {env:{...process.env, TMP:scratch, TEMP:scratch, TMPDIR:scratch}, stdio:['ignore','ignore','ignore','pipe','pipe'],windowsHide:true})
    const exit = once(edge,'exit').catch(()=>{})
    const call = connect(edge)
    // A killed launcher can close the receipt channel before an outstanding
    // action completes. Always release the owned browser and disposable profile.
    function disconnected() {
        input.close()
        process.stdin.destroy()
        call('Browser.close').catch(()=>{})
    }
    process.stdout.on('error', disconnected)
    process.stdout.on('close', () => { if (!input.closed) disconnected() })
    process.stdin.on('error', disconnected)
    // Dedicated workers wait for every response before closing the pipe.
    // CLI callers may send EOF immediately after writing a batch.
    if (process.argv[1] === 'desktop-worker') process.stdin.once('end', disconnected)
    let finished
    try { finished = await session(call, lines, edge.pid, dir) }
    finally {
        input.close()
        if (edge.exitCode === null && edge.pid) {
            call('Browser.close').catch(()=>{})
            const timer = setTimeout(()=>edge.kill(), 5000)
            await exit
            clearTimeout(timer)
        }
        try { await removeProfile(dir) }
        catch (error) {
            if (finished !== 'finish-pdf') throw error
            // No profile paths or messages cross the pipe. Both this receipt
            // and the distinct exit code are required to checkpoint a stage.
            const code = profileErrors.includes(error.code) ? error.code : 'OTHER'
            process.stdout.write('PROFILE_PENDING ' + code + '\n')
            process.exitCode = 73
        }
    }
}
main().catch(() => { process.exitCode = 1; process.stdin.destroy() })
