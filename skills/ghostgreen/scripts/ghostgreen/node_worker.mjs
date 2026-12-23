// Consume structured node:test events. A process exit alone cannot prove a regression.
import { run } from 'node:test'
import { resolve, relative } from 'node:path'
import { writeFileSync } from 'node:fs'

const [output, ...files] = process.argv.slice(2)
const names = [], failures = [], seen = new Set()
let problem = null, summary = null
const root = process.cwd()
try {
  const stream = run({ files: files.map(f => resolve(f)), concurrency: 1, execArgv: [] })
  for await (const {type, data} of stream) {
    if (type === 'test:summary' && !data.file) summary = data.counts
    if (type !== 'test:pass' && type !== 'test:fail') continue
    if (data.skip || data.todo) problem = 'skipped'
    const err = data.details?.error
    if (err?.failureType === 'subtestsFailed') continue
    if (data.details?.type === 'suite' && !err) continue
    const file = relative(root, data.entryFile || data.file || '').replaceAll('\\', '/')
    const key = file + '::' + data.name
    seen.add(file)
    names.push(key)
    if (type === 'test:fail') {
      if (err?.cause?.code === 'ERR_ASSERTION') failures.push(key)
      else problem = 'runtime'
    }
  }
  if (!names.length || files.some(f => !seen.has(f))) problem ||= 'empty'
  if (!summary || summary.cancelled || summary.skipped || summary.todo ||
      summary.failed !== failures.length || summary.passed + summary.failed !== names.length) {
    problem ||= 'runtime'
  }
} catch {
  problem = 'load'
}
writeFileSync(output, JSON.stringify(problem ? {problem} : {names, failures}))
