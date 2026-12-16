import { describe, expect, it } from 'vitest'
import { formatSalary, plural } from './format'

describe('formatSalary', () => {
  it('shows annual salaries in thousands', () => {
    expect(formatSalary({ salary_min: 26000, salary_max: 34000 })).toBe('£26k–£34k')
  })
  it('keeps one decimal for non-round thousands', () => {
    expect(formatSalary({ salary_min: 27500, salary_max: 27500 })).toBe('£27.5k')
  })
  it('shows small day or project rates in full instead of "£0k"', () => {
    expect(formatSalary({ salary_min: 250, salary_max: 450 })).toBe('£250–£450')
  })
  it('handles a missing end of the range', () => {
    expect(formatSalary({ salary_min: 40000 })).toBe('From £40k')
    expect(formatSalary({ salary_max: 55000 })).toBe('Up to £55k')
  })
  it('says when no salary is given', () => {
    expect(formatSalary({})).toBe('Salary not stated')
    expect(formatSalary(null)).toBe('Salary not stated')
  })
})

describe('plural', () => {
  it('uses the singular only for exactly one', () => {
    expect(plural(1, 'applicant')).toBe('1 applicant')
    expect(plural(0, 'applicant')).toBe('0 applicants')
    expect(plural(3, 'view')).toBe('3 views')
  })
})
