// Shared display helpers for job data.

const money = (n) => {
  if (n >= 1000) {
    const k = n / 1000
    return `£${Number.isInteger(k) ? k : k.toFixed(1)}k`
  }
  return `£${n.toLocaleString('en-GB')}`
}

/**
 * Salary label for a job card.
 * Annual salaries show as "£26k–£34k". Small figures (day or project rates,
 * e.g. a freelance £250–£450) are shown in full instead of being rounded
 * down to "£0k–£0k".
 */
export function formatSalary(job) {
  const min = Number(job?.salary_min) || 0
  const max = Number(job?.salary_max) || 0
  if (!min && !max) return 'Salary not stated'
  if (min && max) return min === max ? money(min) : `${money(min)}–${money(max)}`
  return min ? `From ${money(min)}` : `Up to ${money(max)}`
}

export const JOB_TYPE_LABEL = {
  full_time: 'Full-time', part_time: 'Part-time', contract: 'Contract',
  freelance: 'Freelance', internship: 'Internship',
}

export const WORK_MODE_LABEL = { onsite: 'On-site', remote: 'Remote', hybrid: 'Hybrid' }

/** "1 applicant", "3 applicants". */
export const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`
