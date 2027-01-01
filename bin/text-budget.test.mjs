import { test } from 'node:test'
import assert from 'node:assert/strict'
import { check } from './text-budget.mjs'

const task = (t) => t === 'merge-docs'
const budget = { max: { total: 1000, 'a.md': 500 }, raises: [] }

test('text within its budget passes, and small drift is allowed', () => {
  assert.deepEqual(check({ total: 1000, 'a.md': 550 }, budget, budget, task), [])
})

test('growth and new files fail', () => {
  assert.match(check({ total: 1000, 'a.md': 700 }, budget, budget, task)[0], /a\.md: 700 bytes, budget 500/)
  assert.match(check({ total: 1000, 'b.md': 1 }, budget, budget, task)[0], /b\.md: new text without a budget/)
  assert.match(check({ total: 1200, 'a.md': 500 }, budget, budget, task)[0], /total/)
})

test('a higher budget needs a rule, a reason, a real task and the user', () => {
  const sizes = { total: 1000, 'a.md': 700 }
  const raised = (extra) => check(sizes, { max: { total: 1000, 'a.md': 700 }, raises: extra ? [{ file: 'a.md', bytes: 700, ...extra }] : [] }, budget, task)
  const why = { rule: 'r', whyNoCheck: 'w' }
  assert.match(raised()[0], /without a new "raises"/)
  assert.match(raised({ rule: 'r' })[0], /whyNoCheck/)
  assert.match(raised({ ...why, evidence: 'nope' })[0], /evidence/)
  assert.match(raised({ ...why, evidence: 'merge-docs' })[0], /only the user/)
  assert.deepEqual(raised({ ...why, evidence: 'merge-docs', approvedBy: 'user' }), [])
})

test('an old approval cannot be used again', () => {
  const r = { file: 'a.md', bytes: 700, rule: 'r', whyNoCheck: 'w', evidence: 'merge-docs', approvedBy: 'user' }
  const base = { max: { total: 1000, 'a.md': 500 }, raises: [r] }
  assert.match(check({ 'a.md': 700 }, { max: { total: 1000, 'a.md': 700 }, raises: [r] }, base, task)[0], /without a new/)
})
