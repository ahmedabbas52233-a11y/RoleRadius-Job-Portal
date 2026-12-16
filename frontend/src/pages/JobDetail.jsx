import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { ChevronRight, CheckCircle2, ArrowRight } from 'lucide-react'
import { formatDistanceToNow, format } from 'date-fns'
import toast from 'react-hot-toast'
import { jobsAPI, applicationsAPI, matchingAPI } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import OpenToWorkNudge from '../components/OpenToWorkNudge'
import CompanyMark from '../components/CompanyMark'
import MatchBreakdown from '../components/MatchBreakdown'
import JobCard, { MatchPill } from '../components/JobCard'
import { formatSalary, JOB_TYPE_LABEL, WORK_MODE_LABEL } from '../utils/format'

const EXP_LABELS = { entry: 'Entry level', mid: 'Mid level', senior: 'Senior', lead: 'Lead', executive: 'Executive' }

// Seeded and posted jobs often list points separated by " · " or new lines.
function toPoints(text = '') {
  return text.split(/\s·\s|\n+/).map((s) => s.trim()).filter(Boolean)
}

function Section({ title, text }) {
  if (!text) return null
  const points = toPoints(text)
  return (
    <section className="mb-8">
      <h2 className="text-lg font-semibold mb-3" style={{ color: 'var(--text-1)' }}>{title}</h2>
      {points.length > 1 ? (
        <ul className="space-y-2 list-disc pl-5 marker:text-[#666]" style={{ color: 'var(--text-2)' }}>
          {points.map((p) => <li key={p}>{p}</li>)}
        </ul>
      ) : (
        <p className="whitespace-pre-line leading-relaxed" style={{ color: 'var(--text-2)' }}>{text}</p>
      )}
    </section>
  )
}

export default function JobDetail() {
  const { id } = useParams()
  const { isAuthenticated, isCandidate, profile, refreshProfile } = useAuth()
  const [job, setJob] = useState(null)
  const [loading, setLoading] = useState(true)
  const [applying, setApplying] = useState(false)
  const [applied, setApplied] = useState(false)
  const [cover, setCover] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [match, setMatch] = useState(null)
  const [recent, setRecent] = useState([])

  useEffect(() => {
    setLoading(true)
    jobsAPI.detail(id)
      .then(({ data }) => { setJob(data); setApplied(data.has_applied) })
      .catch(() => setJob(null))
      .finally(() => setLoading(false))
    jobsAPI.list({ page_size: 5, ordering: '-created_at' })
      .then(({ data }) => setRecent((data.results || []).filter((j) => j.id !== id).slice(0, 4)))
      .catch(() => {})
  }, [id])

  useEffect(() => {
    if (!isCandidate) return
    matchingAPI.matchedJobs({ top: 50, min_score: 0 })
      .then(({ data }) => setMatch((data.results || []).find((m) => m.id === id) || null))
      .catch(() => {})
  }, [isCandidate, id])

  const handleApply = async (e) => {
    e.preventDefault(); setApplying(true)
    try {
      await applicationsAPI.apply(id, { cover_letter: cover })
      setApplied(true); setShowForm(false); toast.success('Application submitted')
    } catch (err) { toast.error(err.response?.data?.detail || 'Could not submit application') }
    finally { setApplying(false) }
  }

  if (loading) return (
    <div className="page-container py-20 flex justify-center">
      <div className="w-8 h-8 border-4 rounded-full animate-spin" style={{ borderColor: 'var(--surface-3)', borderTopColor: 'var(--primary)' }} />
    </div>
  )

  if (!job) return (
    <div className="page-container py-20 text-center">
      <h1 className="page-title mb-4">Job not found</h1>
      <Link to="/jobs" className="btn-secondary">Browse jobs</Link>
    </div>
  )

  const applyPanel = applied ? (
    <div>
      <p className="flex items-center gap-2 font-medium" style={{ color: 'var(--match)' }}>
        <CheckCircle2 className="w-5 h-5" aria-hidden="true" /> Application submitted
      </p>
      <p className="text-sm mt-1" style={{ color: 'var(--text-3)' }}>You can follow its progress on your dashboard.</p>
      <div className="mt-4"><OpenToWorkNudge visibility={profile?.visibility} variant="post-apply" onEnabled={refreshProfile} /></div>
    </div>
  ) : !isAuthenticated ? (
    <div className="flex flex-col gap-2">
      <Link to={`/login?next=/jobs/${job.id}`} className="btn-primary">Sign in to apply</Link>
      <Link to="/register" className="btn-secondary">Create account</Link>
    </div>
  ) : !isCandidate ? (
    <p className="text-sm" style={{ color: 'var(--text-3)' }}>Only candidates can apply.</p>
  ) : !showForm ? (
    <button onClick={() => setShowForm(true)} className="btn-primary">Apply now</button>
  ) : (
    <form onSubmit={handleApply}>
      <label htmlFor="cover" className="label">Cover letter (optional)</label>
      <textarea id="cover" value={cover} onChange={(e) => setCover(e.target.value)} className="input h-32 resize-none mb-3" placeholder="Why you're a good fit for this role" />
      <div className="flex flex-wrap gap-2">
        <button type="submit" disabled={applying} className="btn-primary">{applying ? 'Submitting…' : 'Submit application'}</button>
        <button type="button" onClick={() => setShowForm(false)} className="btn-secondary">Cancel</button>
      </div>
    </form>
  )

  return (
    <div>
      <header className="hero-band">
        <div className="page-container pt-10 pb-10 sm:pt-14 sm:pb-12">
          <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-sm mb-5" style={{ color: 'var(--text-2)' }}>
            <Link to="/jobs" className="hover:underline tap-target">All jobs</Link>
            <ChevronRight className="w-3.5 h-3.5" aria-hidden="true" />
            <span className="truncate" style={{ color: 'var(--text-1)' }}>{job.title}</span>
          </nav>
          <h1 className="display-title" style={{ fontSize: 'clamp(2rem,5.5vw,4rem)' }}>{job.title}</h1>
          <div className="flex items-center gap-3 mt-5">
            <CompanyMark name={job.company_name} logo={job.company_logo} size={32} />
            <span className="text-xl font-medium" style={{ color: 'var(--text-1)' }}>{job.company_name}</span>
          </div>
          <div className="meta-pipes mt-4 text-[15px]">
            {job.category && <span>{job.category}</span>}
            <span>{JOB_TYPE_LABEL[job.job_type]}</span>
            <span>{WORK_MODE_LABEL[job.work_mode]}</span>
            <span>{job.location}</span>
            <span>{EXP_LABELS[job.experience_level]}</span>
            <span className="tabular">{formatSalary(job)}</span>
          </div>
        </div>
      </header>

      <div className="page-container py-10">
        <div className="grid lg:grid-cols-[minmax(0,1fr)_320px] gap-8 lg:gap-10 items-start">
          <div className="min-w-0 order-2 lg:order-1">
            <Section title="About the role" text={job.description} />
            <Section title="Responsibilities" text={job.responsibilities} />
            <Section title="Requirements" text={job.requirements} />
            {job.skills_required?.length > 0 && (
              <section className="mb-8">
                <h2 className="text-lg font-semibold mb-3" style={{ color: 'var(--text-1)' }}>Skills</h2>
                <div className="flex flex-wrap gap-2">
                  {job.skills_required.map((s) => (
                    <span key={s} className="px-3 py-1 rounded-full text-sm" style={{ background: 'var(--surface-3)', color: 'var(--text-2)' }}>{s}</span>
                  ))}
                </div>
              </section>
            )}
            <div className="flex flex-wrap gap-3">
              {!applied && isCandidate && !showForm && <button onClick={() => { setShowForm(true); window.scrollTo({ top: 0, behavior: 'smooth' }) }} className="btn-primary">Apply now</button>}
              <Link to="/jobs" className="btn-secondary">Back to all jobs</Link>
            </div>
          </div>

          <aside className="order-1 lg:order-2 space-y-4 lg:sticky lg:top-24">
            <div className="card p-5">
              <h2 className="font-medium" style={{ color: 'var(--text-1)' }}>{job.title}</h2>
              <div className="flex items-center gap-2 mt-2 text-sm" style={{ color: 'var(--text-2)' }}>
                <CompanyMark name={job.company_name} logo={job.company_logo} size={22} /> {job.company_name}
              </div>
              <p className="text-sm mt-3" style={{ color: 'var(--text-3)' }}>
                Posted {format(new Date(job.created_at), 'd MMM yyyy')} ({formatDistanceToNow(new Date(job.created_at), { addSuffix: true })})
              </p>
              <div className="mt-4">{applyPanel}</div>
            </div>

            {match && (
              <div className="card p-5">
                <div className="flex items-center justify-between mb-3">
                  <h2 className="font-medium" style={{ color: 'var(--text-1)' }}>Your match</h2>
                  <MatchPill score={match.match_score} />
                </div>
                <MatchBreakdown breakdown={match} />
              </div>
            )}
          </aside>
        </div>

        {recent.length > 0 && (
          <section className="mt-16" aria-labelledby="recent-title">
            <h2 id="recent-title" className="text-lg font-medium mb-4" style={{ color: 'var(--text-1)' }}>Recent jobs</h2>
            <div className="space-y-3 lg:max-w-[calc(100%-360px)]">
              {recent.map((j) => <JobCard key={j.id} job={j} />)}
            </div>
            <Link to="/jobs" className="btn-secondary mt-5">Show all jobs <ArrowRight className="w-4 h-4" aria-hidden="true" /></Link>
          </section>
        )}
      </div>
    </div>
  )
}
