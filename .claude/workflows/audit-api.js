export const meta = {
  name: 'audit-api',
  description: 'Audit app/main.py in 3 endpoint groups, then verify all findings with one agent (4 Sonnet agents, read-only)',
  phases: [{ title: 'Audit', detail: '3 agents, one per endpoint group' }, { title: 'Verify', detail: '1 agent rejects wrong findings' }],
}
const FINDINGS = {
  type: 'object',
  properties: { findings: { type: 'array', items: { type: 'object', properties: {
    id: { type: 'string' }, file: { type: 'string' }, line: { type: 'string' },
    issue: { type: 'string' }, risk: { type: 'string' }, fix: { type: 'string' } },
    required: ['id', 'file', 'line', 'issue', 'risk', 'fix'] } } },
  required: ['findings'],
}
const VERDICTS = {
  type: 'object',
  properties: { verdicts: { type: 'array', items: { type: 'object', properties: {
    id: { type: 'string' }, confirmed: { type: 'boolean' }, reason: { type: 'string' },
    file: { type: 'string' }, line: { type: 'string' }, risk: { type: 'string' }, fix: { type: 'string' } },
    required: ['id', 'confirmed', 'reason', 'file', 'line', 'risk', 'fix'] } } },
  required: ['verdicts'],
}
const GROUPS = [
  { key: 'A', ep: 'GET /, POST /expenses, GET /expenses', pre: 'A' },
  { key: 'B', ep: 'GET /expenses/totals, PUT /expenses/{expense_id}', pre: 'B' },
  { key: 'C', ep: 'csv_safe helper, GET /expenses/export, DELETE /expenses/{expense_id}', pre: 'C' },
]
phase('Audit')
const results = await parallel(GROUPS.map(g => () => agent(
  `Read-only audit; do NOT modify any files. Find these in app/main.py and audit them: ${g.ep}. Also read app/models.py and app/db.py for context. Look for missing validation, wrong HTTP status codes, and unclear error messages. Money is integer paise. Only report issues you can point to in the code. Give each finding an id like ${g.pre}1, ${g.pre}2, and a file, line, issue, risk and suggested fix.`,
  { label: `audit:${g.key}`, phase: 'Audit', model: 'sonnet', schema: FINDINGS })))
const all = results.filter(Boolean).flatMap(r => r.findings)
log(`${all.length} findings from audit agents`)
phase('Verify')
const v = await agent(
  `Read-only verification; do NOT modify any files. Project: this repository. Check EVERY finding below against the actual code in app/main.py, app/models.py and app/db.py. Try to refute each one. Reject findings that are wrong, speculative, cosmetic only, by-design, or not a real defect. For confirmed ones, correct file, line, risk and fix. Return one verdict per finding.\n\n${JSON.stringify(all, null, 1)}`,
  { label: 'verify', phase: 'Verify', model: 'sonnet', schema: VERDICTS })
return v.verdicts.filter(x => x.confirmed)