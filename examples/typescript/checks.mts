import { test } from 'node:test'
import assert from 'node:assert/strict'
import { available } from './target.mts'

test('show open seats', () => assert.equal(available(5, 3), 2))
test('show zero when full', () => assert.equal(available(4, 4), 0))
