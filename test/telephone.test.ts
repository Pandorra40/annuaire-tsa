import { describe, expect, it } from 'vitest'
import {
  formatTelephoneAffichage,
  ressembleAUnTelephone,
  telephoneHref
} from '../app/utils/telephone'

describe('formatTelephoneAffichage', () => {
  it('groupe un mobile FR', () => {
    expect(formatTelephoneAffichage('0660813676')).toBe('06 60 81 36 76')
  })
})

describe('telephoneHref', () => {
  it('produit un tel: compact', () => {
    expect(telephoneHref('06 60 81 36 76')).toBe('tel:0660813676')
  })
})

describe('ressembleAUnTelephone', () => {
  it('détecte un n° collé ou espacé', () => {
    expect(ressembleAUnTelephone('0767258808')).toBe(true)
    expect(ressembleAUnTelephone('07 67 25 88 08')).toBe(true)
  })
  it('ignore une vraie adresse', () => {
    expect(ressembleAUnTelephone('84 rue Grignan')).toBe(false)
    expect(ressembleAUnTelephone('MARSEILLE')).toBe(false)
  })
})
