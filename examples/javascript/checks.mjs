import { test } from 'node:test'
import assert from 'node:assert/strict'
import { displayCount } from './target.mjs'

test('show a positive count', () => assert.equal(displayCount(5), 5))
test('fall back for null', () => assert.equal(displayCount(null), 'unknown'))
