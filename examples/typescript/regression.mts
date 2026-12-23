import { test } from 'node:test'
import assert from 'node:assert/strict'
import { available } from './target.mts'

test('clamp overbooking to zero', () => assert.equal(available(4, 5), 0))
