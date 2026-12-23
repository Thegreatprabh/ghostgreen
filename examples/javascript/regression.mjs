import { test } from 'node:test'
import assert from 'node:assert/strict'
import { displayCount } from './target.mjs'

test('zero is a real count', () => assert.equal(displayCount(0), 0))
