import { useState, memo } from 'react'
import { Link } from 'react-router-dom'
import { Bookmark, BookmarkCheck } from 'lucide-react'
import toast from 'react-hot-toast'
import { formatDistanceToNow } from 'date-fns'
import { jobsAPI } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import MatchBreakdown from './MatchBreakdown'
import CompanyMark from './CompanyMark'
import { formatSalary, JOB_TYPE_LABEL, WORK_MODE_LABEL } from '../utils/format'

export function scoreTone(score) {
  if (score >= 70) return { bg: 'var(--match-light)', color: 'var(--match)' }
  if (score >= 45) return { bg: 'rgba(251,191,36,.14)', color: '#fcd34d' }
  return { bg: 'var(--surface-3)', color: 'var(--text-2)' }
}

export function MatchPill({ score }) {
  if (score == null) return null
  const tone = scoreTone(score)
  return <span className="match-pill" style={{ background: tone.bg, color: tone.color }}>{Math.round(score)}% match</span>
}

/**
 * Job row in the style of the Jobhub template: company mark, title and
 * company on the left, pipe-separated details underneath, posted date on the
 * right. Used on the jobs list and the candidate dashboard.
 */
function JobCard({ job, match, onSaveToggle, showBreakdown = false, onView }) {
  const { isAuthenticated, isCandidate } = useAuth()
  const [saved, setSaved] = useState(job.is_saved || false)
  const [saving, setSaving] = useState(false)
  const score = match?.match_score ?? job.match_score
  const breakdown = match || job

  const handleSave = async (e) => {
    e.preventDefault(); e.stopPropagation()
    if (!isAuthenticated) { toast.error('Sign in to save jobs'); return }
    if (!isCandidate) { toast.error('Only candidates can save jobs'); return }
    setSaving(true)
    try {
      await jobsAPI.saveJob(job.id)
      const next = !saved
      setSaved(next)
      toast.success(next ? 'Job saved' : 'Removed from saved jobs')
      onSaveToggle?.(job.id, next)
    } catch { toast.error('Could not save job') }
    finally { setSaving(false) }
  }

  const titleEl = onView ? (
    <button type="button" onClick={() => onView(job)} className="text-left font-semibold text-[17px] leading-snug hover:underline underline-offset-4 decoration-1 py-0.5" style={{ color: 'var(--text-1)' }}>
      {job.title}
    </button>
  ) : (
    <Link to={`/jobs/${job.id}`} className="font-semibold text-[17px] leading-snug hover:underline underline-offset-4 decoration-1 inline-block py-0.5" style={{ color: 'var(--text-1)' }}>
      {job.title}
    </Link>
  )

  return (
    <article className="card p-4 sm:p-5">
      <div className="flex items-start gap-3 sm:gap-4">
        <CompanyMark name={job.company_name} logo={job.company_logo} size={48} />
        <div className="min-w-0 flex-1">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              {titleEl}
              <p className="text-sm mt-0.5 truncate" style={{ color: 'var(--text-2)' }}>{job.company_name}</p>
            </div>
            <div className="flex items-center gap-1.5 flex-shrink-0">
              <MatchPill score={score} />
              {isCandidate && (
                <button onClick={handleSave} disabled={saving} aria-pressed={saved} aria-label={saved ? `Unsave ${job.title}` : `Save ${job.title}`}
                  className="p-1.5 rounded-lg transition-colors hover:bg-surface-3"
                  style={{ color: saved ? 'var(--primary)' : 'var(--text-3)' }}>
                  {saved ? <BookmarkCheck className="w-4 h-4" aria-hidden="true" /> : <Bookmark className="w-4 h-4" aria-hidden="true" />}
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="mt-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1.5">
        <div className="meta-pipes min-w-0">
          {job.category && <span>{job.category}</span>}
          <span>{JOB_TYPE_LABEL[job.job_type] || job.job_type}</span>
          <span>{job.work_mode === 'remote' ? 'Remote' : job.location}</span>
          {job.work_mode === 'hybrid' && <span>{WORK_MODE_LABEL.hybrid}</span>}
          <span className="tabular">{formatSalary(job)}</span>
        </div>
        <p className="text-sm flex-shrink-0" style={{ color: 'var(--text-3)' }}>
          Posted {formatDistanceToNow(new Date(job.created_at), { addSuffix: true })}
        </p>
      </div>

      {showBreakdown && breakdown.matched_skills !== undefined && (
        <div className="mt-4">
          <MatchBreakdown breakdown={{
            matched_skills: breakdown.matched_skills,
            missing_skills: breakdown.missing_skills,
            location_compatible: breakdown.location_compatible,
            experience_fit: breakdown.experience_fit,
            job_type_compatible: breakdown.job_type_compatible,
            salary_compatible: breakdown.salary_compatible,
          }} />
        </div>
      )}
    </article>
  )
}

export default memo(JobCard)
