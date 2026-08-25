import { describe, expect, it } from 'vitest'

import { mask } from '../src/utils/masking'

describe('masking utility (display-side)', () => {
  it('masks a phone number keeping head 3 + tail 4', () => {
    expect(mask('13912345678')).toBe('139****5678')
  })

  it('masks an id card number', () => {
    expect(mask('110101199001011234')).toBe('110***********1234')
  })

  it('fully masks short values', () => {
    expect(mask('ab')).toBe('**')
  })

  it('handles null and empty strings', () => {
    expect(mask(null)).toBe(null)
    expect(mask('')).toBe('')
  })
})
