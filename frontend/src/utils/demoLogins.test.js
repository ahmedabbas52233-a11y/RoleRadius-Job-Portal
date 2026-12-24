import { describe, it, expect } from 'vitest'
import { DEMO_ACCOUNTS, DEMO_PASSWORD } from './demoLogins'

describe('demo accounts on the sign-in page', () => {
  it('lists one candidate and one recruiter', () => {
    expect(DEMO_ACCOUNTS.map(a => a.role).sort()).toEqual(['Candidate', 'Recruiter'])
  })

  it('only lists accounts created by the seed_jobs command', () => {
    // Keep in sync with backend/jobs/management/commands/seed_jobs.py
    expect(DEMO_ACCOUNTS.map(a => a.email)).toEqual(['priya.sharma@email.com', 'hr@techcorp.com'])
    expect(DEMO_PASSWORD).toBe('demo1234')
  })
})
