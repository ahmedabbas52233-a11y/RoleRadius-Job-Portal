import { useState, useEffect, useMemo, useRef, useCallback } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import {
  Search, ArrowRight, Upload, RefreshCw, FileText, X, Plus, Minus, Sparkles, LayoutGrid, Building2, ListChecks,
  Code2, BarChart3, Palette, Megaphone, HeartPulse, Landmark, Hotel, Scale, Gamepad2,
  ShoppingBag, Heart, HardHat, Newspaper, Leaf, GraduationCap, Server, Smartphone, Briefcase,
} from 'lucide-react'
import { jobsAPI, matchingAPI, authAPI, fetchAllPages } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import MatchBreakdown from '../components/MatchBreakdown'
import CompanyMark from '../components/CompanyMark'
import JobCard, { MatchPill, scoreTone } from '../components/JobCard'
import { formatSalary, JOB_TYPE_LABEL, WORK_MODE_LABEL } from '../utils/format'

// Keep in step with WEIGHTS in backend/matching/engine.py.
const SCORE_PARTS = [
  { label: 'CV and job text similarity', weight: 40 },
  { label: 'Required skills you have', weight: 25 },
  { label: 'Location and work mode', weight: 15 },
  { label: 'Experience level', weight: 10 },
  { label: 'Job type', weight: 5 },
  { label: 'Salary', weight: 5 },
]

const INDUSTRY_ICONS = {
  'Software Engineering': Code2, 'Data Science': BarChart3, 'Design & UX': Palette,
  'Marketing': Megaphone, 'Healthcare Technology': HeartPulse, 'Finance & Fintech': Landmark,
  'Hospitality & Tourism': Hotel, 'Legal Services': Scale, 'Gaming': Gamepad2,
  'Retail & E-commerce': ShoppingBag, 'Charity & Non-profit': Heart,
  'Architecture & Construction': HardHat, 'Media & Journalism': Newspaper,
  'Sustainability': Leaf, 'Education Technology': GraduationCap,
  'DevOps & Infrastructure': Server, 'Mobile Development': Smartphone,
}

const QUICK_FILTERS = [
  { label: 'Python', params: { search: 'Python' } },
  { label: 'React', params: { search: 'React' } },
  { label: 'Remote', params: { work_mode: 'remote' } },
  { label: 'Internship', params: { job_type: 'internship' } },
  { label: 'Healthcare', params: { category: 'Healthcare' } },
  { label: 'Finance', params: { category: 'Finance' } },
]

const FAQS = [
  ['Is RoleRadius free for job seekers?', 'Yes. Creating an account, uploading a CV, seeing match scores and applying are all free.'],
  ['How is a match score worked out?', 'Each score is out of 100. 40% comes from how closely the wording of your CV matches the job advert. The rest comes from five checks: your skills (25%), location and work mode (15%), experience level (10%), job type (5%) and salary (5%).'],
  ['What CV files can I upload?', 'PDF, DOCX or TXT files up to 5 MB. The file is checked to make sure its content matches its type, then its text is used for matching.'],
  ['Who can see my profile?', 'You choose. "Actively looking" and "Open to offers" let recruiters find you in talent search. "Not visible" hides you from search; recruiters still see your details on jobs you apply to.'],
  ['Can companies post jobs?', 'Yes. Recruiters create an account, post jobs, move applicants through each stage and record interview rounds. Teams can share jobs using a company join code.'],
]

function cvFileName(url) {
  if (!url) return null
  try { return decodeURIComponent(url.split('?')[0].split('/').pop()) } catch { return null }
}

function Eyebrow({ icon: Icon, children }) {
  return (
    <p className="eyebrow mb-3">
      <Icon className="w-3.5 h-3.5" aria-hidden="true" /> {children}
    </p>
  )
}

function SectionHead({ icon, eyebrow, title, sub, center = true }) {
  return (
    <div className={`mb-10 ${center ? 'text-center mx-auto' : ''} max-w-2xl`}>
      <Eyebrow icon={icon}>{eyebrow}</Eyebrow>
      <h2 className="font-semibold tracking-[-0.04em]" style={{ fontSize: 'clamp(1.9rem,4vw,3rem)', lineHeight: 1.15, color: 'var(--text-1)' }}>{title}</h2>
      {sub && <p className="mt-3 text-lg" style={{ color: 'var(--text-2)' }}>{sub}</p>}
    </div>
  )
}

/* ── Signed-in candidate: personal match card ───────────────────────── */
function CandidateMatchCard({ profile, matches, loading, updatedAt, onRescore, onUpload, uploading }) {
  const fileRef = useRef(null)
  const cvName = cvFileName(profile?.cv_url)
  const skills = profile?.skills || []
  const top = matches.slice(0, 3)

  return (
    <div className="card p-5 sm:p-6">
      <div className="flex items-start justify-between gap-3 mb-4">
        <div className="min-w-0">
          <p className="text-sm font-medium" style={{ color: 'var(--text-1)' }}>Your match preview</p>
          <p className="mt-1 flex items-center gap-1.5 text-sm" style={{ color: 'var(--text-2)' }}>
            <FileText className="w-4 h-4 flex-shrink-0" style={{ color: 'var(--primary-text)' }} aria-hidden="true" />
            <span className="truncate">{cvName || 'No CV uploaded yet'}</span>
          </p>
        </div>
        <button type="button" onClick={onRescore} disabled={loading} className="btn-secondary px-3 py-1.5 text-xs" aria-label="Recalculate my match scores">
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} aria-hidden="true" /> Re-score
        </button>
      </div>

      {skills.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-5" aria-label="Skills on your profile">
          {skills.slice(0, 6).map((s) => (
            <span key={s} className="px-2.5 py-0.5 rounded-full text-xs" style={{ background: 'var(--surface-3)', color: 'var(--text-2)' }}>{s}</span>
          ))}
          {skills.length > 6 && <span className="px-1 py-0.5 text-xs" style={{ color: 'var(--text-3)' }}>+{skills.length - 6}</span>}
        </div>
      )}

      <div aria-live="polite">
        {loading && top.length === 0 ? (
          <div className="space-y-3">{[0, 1, 2].map((i) => <div key={i} className="skeleton h-12" aria-hidden="true" />)}</div>
        ) : top.length === 0 ? (
          <p className="text-sm" style={{ color: 'var(--text-2)' }}>
            No scores yet. <Link to="/profile" className="font-medium" style={{ color: 'var(--primary-text)' }}>Add skills or upload a CV</Link> and your best matches show here.
          </p>
        ) : (
          <ol className="space-y-4">
            {top.map((m) => (
              <li key={m.id}>
                <div className="flex items-baseline justify-between gap-3 mb-1.5">
                  <Link to={`/jobs/${m.id}`} className="text-sm font-medium truncate hover:underline py-0.5" style={{ color: 'var(--text-1)' }}>{m.title}</Link>
                  <span className="text-sm font-semibold tabular" style={{ color: scoreTone(m.match_score).color }}>{Math.round(m.match_score)}%</span>
                </div>
                <div className="h-1.5 rounded-full overflow-hidden" style={{ background: 'var(--surface-3)' }}>
                  <div className="h-full rounded-full transition-all duration-700" style={{ width: `${Math.min(100, m.match_score)}%`, background: scoreTone(m.match_score).color }} />
                </div>
                <p className="text-xs mt-1.5" style={{ color: 'var(--text-3)' }}>{m.company_name} · {m.matched_skills?.length || 0} of your skills match</p>
              </li>
            ))}
          </ol>
        )}
      </div>

      <div className="mt-5 pt-4 border-t flex items-center justify-between gap-3 flex-wrap" style={{ borderColor: 'var(--border)' }}>
        <span className="text-xs" style={{ color: 'var(--text-3)' }}>
          {updatedAt ? `Scored at ${updatedAt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}` : ''}
        </span>
        <input ref={fileRef} type="file" accept=".pdf,.docx,.txt" className="hidden"
          onChange={(e) => { const f = e.target.files?.[0]; if (f) onUpload(f); e.target.value = '' }} />
        <button type="button" onClick={() => fileRef.current?.click()} disabled={uploading} className="btn-ghost text-xs px-2 py-1.5">
          <Upload className="w-3.5 h-3.5" aria-hidden="true" /> {uploading ? 'Uploading…' : cvName ? 'Replace CV' : 'Upload CV'}
        </button>
      </div>
    </div>
  )
}

/* ── Visitors and recruiters: how a score is built ──────────────────── */
function ScoreRecipeCard({ isRecruiter }) {
  return (
    <div className="card p-5 sm:p-6">
      <p className="text-sm font-medium mb-1" style={{ color: 'var(--text-1)' }}>How a score is worked out</p>
      <p className="text-sm mb-5" style={{ color: 'var(--text-2)' }}>Each job gets a score from 0 to 100, made of six parts:</p>
      <ul className="space-y-3">
        {SCORE_PARTS.map(({ label, weight }) => (
          <li key={label}>
            <div className="flex justify-between gap-3 text-sm mb-1">
              <span style={{ color: 'var(--text-1)' }}>{label}</span>
              <span className="tabular" style={{ color: 'var(--text-2)' }}>{weight}%</span>
            </div>
            <div className="h-1.5 rounded-full overflow-hidden" style={{ background: 'var(--surface-3)' }}>
              <div className="h-full rounded-full" style={{ width: `${weight * 2.5}%`, background: 'var(--primary)' }} />
            </div>
          </li>
        ))}
      </ul>
      <p className="text-xs mt-5 pt-4 border-t" style={{ color: 'var(--text-3)', borderColor: 'var(--border)' }}>
        {isRecruiter
          ? <>Recruiters see the same breakdown for each applicant on the <Link to="/recruiter/dashboard" className="font-medium" style={{ color: 'var(--primary-text)' }}>dashboard</Link>.</>
          : <><Link to="/login" className="font-medium" style={{ color: 'var(--primary-text)' }}>Sign in</Link> as a candidate to see your own scores.</>}
      </p>
    </div>
  )
}

/* ── Quick-look side panel ──────────────────────────────────────────── */
function RolePreview({ job, match, isCandidate, onClose }) {
  const closeRef = useRef(null)
  useEffect(() => {
    closeRef.current?.focus()
    const onKey = (e) => { if (e.key === 'Escape') onClose() }
    document.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'
    return () => { document.removeEventListener('keydown', onKey); document.body.style.overflow = '' }
  }, [onClose])

  return (
    <div className="fixed inset-0 z-50 flex justify-end" role="dialog" aria-modal="true" aria-labelledby="preview-title">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} aria-hidden="true" />
      <div className="relative w-full max-w-md h-full overflow-y-auto p-6 animate-fade-up border-l" style={{ background: 'var(--surface)', borderColor: 'var(--border)' }}>
        <div className="flex items-start justify-between gap-3 mb-1">
          <h2 id="preview-title" className="text-xl font-semibold leading-snug" style={{ color: 'var(--text-1)' }}>{job.title}</h2>
          <button ref={closeRef} type="button" onClick={onClose} className="btn-ghost p-2" aria-label="Close preview"><X className="w-5 h-5" aria-hidden="true" /></button>
        </div>
        <p className="text-sm mb-5" style={{ color: 'var(--text-2)' }}>{job.company_name} · {job.location}</p>

        <dl className="grid grid-cols-2 gap-2.5 text-sm mb-6">
          {[
            ['Type', JOB_TYPE_LABEL[job.job_type] || job.job_type],
            ['Work mode', WORK_MODE_LABEL[job.work_mode] || job.work_mode],
            ['Salary', formatSalary(job)],
            ['Industry', job.category || '—'],
          ].map(([k, v]) => (
            <div key={k} className="p-3 rounded-lg" style={{ background: 'var(--surface-3)' }}>
              <dt className="text-xs" style={{ color: 'var(--text-3)' }}>{k}</dt>
              <dd className="font-medium tabular" style={{ color: 'var(--text-1)' }}>{v}</dd>
            </div>
          ))}
        </dl>

        {match ? (
          <div className="mb-6">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-sm font-medium" style={{ color: 'var(--text-1)' }}>Your match</h3>
              <MatchPill score={match.match_score} />
            </div>
            <MatchBreakdown breakdown={match} />
          </div>
        ) : (
          <div className="mb-6">
            <h3 className="text-sm font-medium mb-2" style={{ color: 'var(--text-1)' }}>Skills asked for</h3>
            <div className="flex flex-wrap gap-1.5">
              {(job.skills_required || []).map((s) => (
                <span key={s} className="px-2.5 py-0.5 rounded-full text-xs" style={{ background: 'var(--surface-3)', color: 'var(--text-2)' }}>{s}</span>
              ))}
            </div>
            {!isCandidate && (
              <p className="text-xs mt-3" style={{ color: 'var(--text-3)' }}>
                <Link to="/login" className="font-medium" style={{ color: 'var(--primary-text)' }}>Sign in</Link> as a candidate to see which of these you match.
              </p>
            )}
          </div>
        )}

        <Link to={`/jobs/${job.id}`} className="btn-primary w-full">Open full job <ArrowRight className="w-4 h-4" aria-hidden="true" /></Link>
      </div>
    </div>
  )
}

function Faq({ q, a }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="card">
      <button type="button" onClick={() => setOpen((o) => !o)} aria-expanded={open}
        className="w-full flex items-center justify-between gap-4 text-left px-5 py-4">
        <span className="font-medium text-[15px]" style={{ color: 'var(--text-1)' }}>{q}</span>
        {open ? <Minus className="w-4 h-4 flex-shrink-0" aria-hidden="true" /> : <Plus className="w-4 h-4 flex-shrink-0" aria-hidden="true" />}
      </button>
      {open && <p className="px-5 pb-4 -mt-1 text-sm leading-relaxed" style={{ color: 'var(--text-2)' }}>{a}</p>}
    </div>
  )
}

/* ── Page ───────────────────────────────────────────────────────────── */
export default function Home() {
  const navigate = useNavigate()
  const { profile, isCandidate, isRecruiter, isAuthenticated, refreshProfile } = useAuth()

  const [search, setSearch] = useState('')
  const [all, setAll] = useState({ count: null, rows: [] })
  // 'loading' | 'ok' | 'error': the categories grid shows placeholders only while loading
  const [allStatus, setAllStatus] = useState('loading')
  const [filter, setFilter] = useState(null)
  const [feed, setFeed] = useState([])
  const [feedLoading, setFeedLoading] = useState(true)
  const [matches, setMatches] = useState([])
  const [matchLoading, setMatchLoading] = useState(false)
  const [scoredAt, setScoredAt] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [preview, setPreview] = useState(null)

  // Real listings power the counts, industries and companies sections.
  // Every page is fetched, so categories and companies stay complete past 100 jobs.
  const loadAll = useCallback(() => {
    setAllStatus('loading')
    fetchAllPages(jobsAPI.list)
      .then((rows) => { setAll({ count: rows.length, rows }); setAllStatus('ok') })
      .catch((err) => {
        console.error('Could not load jobs for the categories section', err?.response?.status, err?.response?.data || err?.message)
        setAllStatus('error')
      })
  }, [])
  useEffect(() => { loadAll() }, [loadAll])

  useEffect(() => {
    setFeedLoading(true)
    jobsAPI.list({ page_size: 5, ordering: '-created_at', ...(filter?.params || {}) })
      .then(({ data }) => setFeed(data.results || []))
      .catch(() => setFeed([]))
      .finally(() => setFeedLoading(false))
  }, [filter])

  const loadMatches = useCallback(() => {
    if (!isCandidate) return
    setMatchLoading(true)
    matchingAPI.matchedJobs({ top: 50, min_score: 0 })
      .then(({ data }) => { setMatches(data.results || []); setScoredAt(new Date()) })
      .catch(() => {})
      .finally(() => setMatchLoading(false))
  }, [isCandidate])
  useEffect(() => { loadMatches() }, [loadMatches])

  const matchById = useMemo(() => Object.fromEntries(matches.map((m) => [m.id, m])), [matches])

  const industries = useMemo(() => {
    const c = {}
    all.rows.forEach((j) => { if (j.category) c[j.category] = (c[j.category] || 0) + 1 })
    return Object.entries(c).sort((a, b) => b[1] - a[1])
  }, [all.rows])

  const companies = useMemo(() => {
    const c = {}
    all.rows.forEach((j) => {
      const e = c[j.company_name] || (c[j.company_name] = { name: j.company_name, logo: j.company_logo, jobs: 0, cats: {} })
      e.jobs += 1
      if (j.category) e.cats[j.category] = (e.cats[j.category] || 0) + 1
    })
    return Object.values(c).sort((a, b) => b.jobs - a.jobs).slice(0, 9)
      .map((e) => ({ ...e, top: Object.entries(e.cats).sort((a, b) => b[1] - a[1])[0]?.[0] }))
  }, [all.rows])

  const handleUpload = async (file) => {
    setUploading(true)
    try {
      await authAPI.uploadCV(file)
      toast.success('CV uploaded. Scores updated.')
      refreshProfile()
      loadMatches()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Upload failed. Use a PDF, DOCX or TXT file under 5 MB.')
    } finally { setUploading(false) }
  }

  const goSearch = (e) => {
    e.preventDefault()
    const q = search.trim()
    navigate(q ? `/jobs?search=${encodeURIComponent(q)}` : '/jobs')
  }

  const applyFilter = (f) => {
    setFilter((cur) => (cur?.label === f.label ? null : f))
    document.getElementById('latest')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  const viewAllHref = filter ? `/jobs?${new URLSearchParams(filter.params).toString()}` : '/jobs'
  const companyCount = new Set(all.rows.map((j) => j.company_name)).size

  return (
    <div>
      {/* Hero */}
      <section className="hero-band">
        <div className="page-container pt-16 pb-16 sm:pt-24 sm:pb-24">
          <p className="inline-flex items-center gap-2 text-sm mb-6 px-3 py-1 rounded-full border" style={{ color: 'var(--text-2)', borderColor: 'var(--border)' }}>
            <Sparkles className="w-3.5 h-3.5" style={{ color: 'var(--primary-text)' }} aria-hidden="true" /> Free for job seekers
          </p>
          <h1 className="display-title max-w-4xl">
            Your dream job is <span style={{ color: '#8f8f8f' }}>closer than you think.</span>
          </h1>
          <p className="mt-6 text-lg sm:text-xl max-w-2xl" style={{ color: 'var(--text-2)' }}>
            Upload your CV and see a match score for {all.count ? <span className="tabular">each of our {all.count} live jobs</span> : 'every live job'}, with the reasons behind it.
          </p>
          <div className="flex flex-wrap gap-3 mt-8">
            <Link to="/jobs" className="btn-primary"><Search className="w-4 h-4" aria-hidden="true" /> Browse all jobs</Link>
            {isCandidate ? (
              <Link to="/profile" className="btn-secondary"><Upload className="w-4 h-4" aria-hidden="true" /> Update CV</Link>
            ) : isRecruiter ? (
              <Link to="/recruiter/post-job" className="btn-secondary"><Plus className="w-4 h-4" aria-hidden="true" /> Post a job</Link>
            ) : (
              <Link to="/register" className="btn-secondary"><Upload className="w-4 h-4" aria-hidden="true" /> Upload your CV</Link>
            )}
          </div>
          {all.count != null && (
            <p className="mt-8 text-sm tabular" style={{ color: 'var(--text-3)' }}>
              {all.count} live jobs · {companyCount} companies · {industries.length} industries
            </p>
          )}
        </div>
      </section>

      {/* Latest jobs */}
      <section id="latest" className="page-container py-20 scroll-mt-16" aria-labelledby="latest-title">
        <div className="text-center mx-auto max-w-2xl mb-8">
          <Eyebrow icon={Briefcase}>Recently posted</Eyebrow>
          <h2 id="latest-title" className="font-semibold tracking-[-0.04em]" style={{ fontSize: 'clamp(1.9rem,4vw,3rem)', lineHeight: 1.15, color: 'var(--text-1)' }}>
            Latest jobs{filter ? `: ${filter.label}` : ''}
          </h2>
        </div>
        <form onSubmit={goSearch} role="search" className="relative max-w-md mx-auto mb-4">
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search all jobs" aria-label="Search all jobs" className="input" style={{ paddingRight: '2.75rem', borderRadius: 999 }} />
          <button type="submit" className="absolute right-1.5 top-1/2 -translate-y-1/2 p-2 rounded-full hover:bg-surface-3" aria-label="Search"><Search className="w-4 h-4" aria-hidden="true" /></button>
        </form>
        <div className="flex flex-wrap justify-center gap-2 mb-8" role="group" aria-label="Filter the latest jobs">
          {QUICK_FILTERS.map((f) => {
            const active = filter?.label === f.label
            return (
              <button key={f.label} type="button" onClick={() => applyFilter(f)} aria-pressed={active}
                className="px-3.5 py-1.5 rounded-full text-sm border transition-colors"
                style={active ? { background: 'var(--primary)', color: '#fff', borderColor: 'var(--primary)' } : { color: 'var(--text-2)', borderColor: 'var(--border)' }}>
                {f.label}
              </button>
            )
          })}
          {filter && <button type="button" onClick={() => setFilter(null)} className="px-2 text-sm" style={{ color: 'var(--primary-text)' }}>Clear</button>}
        </div>

        <div className="max-w-3xl mx-auto" aria-live="polite" aria-busy={feedLoading}>
          {feedLoading ? (
            <div className="space-y-3">{Array(5).fill(0).map((_, i) => <div key={i} className="skeleton h-[112px]" aria-hidden="true" />)}</div>
          ) : feed.length === 0 ? (
            <div className="card p-10 text-center text-sm" style={{ color: 'var(--text-2)' }}>
              {filter ? `No live jobs match "${filter.label}" right now.` : 'No jobs have been posted yet.'}
            </div>
          ) : (
            <div className="space-y-3">
              {feed.map((job) => <JobCard key={job.id} job={job} match={matchById[job.id]} onView={setPreview} />)}
            </div>
          )}
          <div className="text-center mt-8">
            <Link to={viewAllHref} className="btn-primary">Show all jobs <ArrowRight className="w-4 h-4" aria-hidden="true" /></Link>
          </div>
        </div>
      </section>

      {/* Score explanation / personal matches */}
      <section className="border-y" style={{ borderColor: '#262626', background: '#1e1e1e' }} aria-labelledby="score-title">
        <div className="page-container py-20 grid lg:grid-cols-2 gap-10 lg:gap-16 items-center">
          <div className="order-2 lg:order-1 min-w-0">
            {isCandidate ? (
              <CandidateMatchCard profile={profile} matches={matches} loading={matchLoading} updatedAt={scoredAt}
                onRescore={loadMatches} onUpload={handleUpload} uploading={uploading} />
            ) : (
              <ScoreRecipeCard isRecruiter={isRecruiter} />
            )}
          </div>
          <div className="order-1 lg:order-2">
            <Eyebrow icon={ListChecks}>Why RoleRadius</Eyebrow>
            <h2 id="score-title" className="font-semibold tracking-[-0.04em]" style={{ fontSize: 'clamp(1.9rem,4vw,2.75rem)', lineHeight: 1.15, color: 'var(--text-1)' }}>
              A score you can check
            </h2>
            <p className="mt-4 text-lg" style={{ color: 'var(--text-2)' }}>
              Each score compares the wording of your CV with the job advert, then checks your skills, location, experience, preferred job type and salary.
            </p>
            <ul className="mt-6 space-y-3 text-[15px]" style={{ color: 'var(--text-2)' }}>
              <li className="flex gap-3"><span style={{ color: 'var(--primary-text)' }}>01</span> Every live job gets a score from 0 to 100.</li>
              <li className="flex gap-3"><span style={{ color: 'var(--primary-text)' }}>02</span> Open any job to see the skills you have and the ones you are missing.</li>
              <li className="flex gap-3"><span style={{ color: 'var(--primary-text)' }}>03</span> Re-score straight away after you update your CV.</li>
            </ul>
          </div>
        </div>
      </section>

      {/* Industries */}
      <section className="page-container py-20" aria-labelledby="industry-title">
        <SectionHead icon={LayoutGrid} eyebrow="Explore jobs" title={<span id="industry-title">Job categories</span>}
          sub={industries.length ? `${industries.length} industries, from gaming studios to law firms.` : 'From gaming studios to law firms.'} />
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
          {industries.map(([name, count]) => {
            const Icon = INDUSTRY_ICONS[name] || Briefcase
            const f = { label: name, params: { category: name } }
            return (
              <button key={name} type="button" onClick={() => applyFilter(f)} aria-pressed={filter?.label === name}
                className="card flex flex-col items-center justify-center text-center gap-2.5 px-3 py-6 min-h-[132px] hover:bg-surface-3">
                <Icon className="w-6 h-6" style={{ color: 'var(--primary-text)' }} aria-hidden="true" />
                <span className="text-sm font-medium leading-tight" style={{ color: 'var(--text-1)' }}>{name}</span>
                <span className="text-xs tabular" style={{ color: 'var(--text-3)' }}>{count} {count === 1 ? 'job' : 'jobs'}</span>
              </button>
            )
          })}
          {allStatus === 'loading' && Array(8).fill(0).map((_, i) => <div key={i} className="skeleton h-[132px]" aria-hidden="true" />)}
        </div>
        {allStatus === 'error' && (
          <div className="card p-6 text-center" role="alert">
            <p className="text-sm mb-3" style={{ color: 'var(--text-2)' }}>Job categories couldn&apos;t be loaded. Check that the backend server is running.</p>
            <button type="button" onClick={loadAll} className="btn-secondary">Retry</button>
          </div>
        )}
        {allStatus === 'ok' && industries.length === 0 && (
          <p className="text-sm text-center" style={{ color: 'var(--text-3)' }}>No live jobs yet, so there are no categories to show.</p>
        )}
      </section>

      {/* Companies */}
      {companies.length > 0 && (
        <section className="border-y" style={{ borderColor: '#262626', background: '#1e1e1e' }} aria-labelledby="companies-title">
          <div className="page-container py-20">
            <SectionHead icon={Building2} eyebrow="Hiring now" title={<span id="companies-title">Companies hiring</span>} sub="Companies with live roles on RoleRadius." />
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {companies.map((c) => (
                <Link key={c.name} to={`/jobs?search=${encodeURIComponent(c.name)}`} className="card p-5 flex items-start gap-4 hover:bg-surface-3">
                  <CompanyMark name={c.name} logo={c.logo} size={44} />
                  <span className="min-w-0">
                    <span className="block font-medium truncate" style={{ color: 'var(--text-1)' }}>{c.name}</span>
                    <span className="block text-sm mt-0.5" style={{ color: 'var(--text-2)' }}>{c.top || 'Various roles'}</span>
                    <span className="block text-sm mt-2 tabular" style={{ color: 'var(--text-3)' }}>{c.jobs} live {c.jobs === 1 ? 'job' : 'jobs'}</span>
                  </span>
                </Link>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* How it works */}
      <section className="page-container py-20" aria-labelledby="how-title">
        <SectionHead icon={Sparkles} eyebrow="How it works" title={<span id="how-title">From sign-up to a ranked list of jobs</span>} />
        <ol className="grid md:grid-cols-3 gap-4">
          {[
            ['01', 'Build your profile', 'Add your skills and upload your CV as a PDF, DOCX or TXT file.'],
            ['02', 'Get your scores', 'RoleRadius compares your CV and profile with every live job and gives each one a score.'],
            ['03', 'Apply where you fit', 'Check the score and the reasons before you apply, then follow each application on your dashboard.'],
          ].map(([n, title, desc]) => (
            <li key={n} className="card p-6">
              <span className="text-sm font-medium tabular" style={{ color: 'var(--primary-text)' }}>{n}</span>
              <h3 className="font-semibold text-lg mt-3 mb-2" style={{ color: 'var(--text-1)' }}>{title}</h3>
              <p className="text-sm leading-relaxed" style={{ color: 'var(--text-2)' }}>{desc}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* FAQ */}
      <section className="border-t" style={{ borderColor: '#262626' }} aria-labelledby="faq-title">
        <div className="page-container py-20 grid lg:grid-cols-[1fr_1.3fr] gap-10">
          <div>
            <h2 id="faq-title" className="font-semibold tracking-[-0.04em]" style={{ fontSize: 'clamp(1.9rem,4vw,2.75rem)', lineHeight: 1.15, color: 'var(--text-1)' }}>
              Frequently asked questions
            </h2>
            <p className="mt-3" style={{ color: 'var(--text-2)' }}>How scores, CVs and profile visibility work.</p>
          </div>
          <div className="space-y-3">{FAQS.map(([q, a]) => <Faq key={q} q={q} a={a} />)}</div>
        </div>
      </section>

      {/* Call to action */}
      <section className="page-container pb-20">
        <div className="card px-6 py-14 sm:py-16 text-center" style={{ background: '#202020' }}>
          <h2 className="font-semibold tracking-[-0.04em]" style={{ fontSize: 'clamp(1.75rem,4vw,2.5rem)', color: 'var(--text-1)' }}>
            {isAuthenticated ? 'Ready for your next role?' : 'Ready to find your next role?'}
          </h2>
          <p className="mt-3 mb-8 max-w-md mx-auto" style={{ color: 'var(--text-2)' }}>
            {isCandidate ? 'Keep your CV up to date so your scores stay accurate.'
              : isRecruiter ? 'Post a job and see how well each applicant matches it.'
              : 'Create a free account, upload your CV and your scores appear straight away.'}
          </p>
          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            {isCandidate ? <Link to="/dashboard" className="btn-primary">Go to my dashboard</Link>
              : isRecruiter ? <Link to="/recruiter/post-job" className="btn-primary">Post a job</Link>
              : <Link to="/register" className="btn-primary">Create free account</Link>}
            <Link to="/jobs" className="btn-secondary">Browse all jobs</Link>
          </div>
        </div>
      </section>

      {preview && (
        <RolePreview job={preview} match={matchById[preview.id]} isCandidate={isCandidate} onClose={() => setPreview(null)} />
      )}
    </div>
  )
}
