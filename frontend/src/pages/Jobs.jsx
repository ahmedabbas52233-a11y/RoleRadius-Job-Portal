import { useState, useEffect, useCallback } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Search, SlidersHorizontal, X, ChevronLeft, ChevronRight, Briefcase } from 'lucide-react'
import { jobsAPI, matchingAPI } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import JobCard from '../components/JobCard'
import useDebounce from '../hooks/useDebounce'

const JOB_TYPES  = [['full_time', 'Full-time'], ['part_time', 'Part-time'], ['contract', 'Contract'], ['freelance', 'Freelance'], ['internship', 'Internship']]
const WORK_MODES = [['remote', 'Remote'], ['hybrid', 'Hybrid'], ['onsite', 'On-site']]
const EXP_LEVELS = [['entry', 'Entry level'], ['mid', 'Mid level'], ['senior', 'Senior'], ['lead', 'Lead'], ['executive', 'Executive']]
const PAGE_SIZE = 10

// One-choice filter group drawn as checkboxes, like the template's sidebar.
// Ticking the active option again clears it.
function FilterGroup({ title, options, value, onChange }) {
  return (
    <fieldset className="mb-6">
      <legend className="text-[15px] font-medium mb-2.5" style={{ color: 'var(--text-1)' }}>{title}</legend>
      <ul className="space-y-1.5">
        {options.map(([v, label, count]) => (
          <li key={v}>
            <label className="flex items-center gap-2.5 text-sm cursor-pointer select-none" style={{ color: value === v ? 'var(--text-1)' : 'var(--text-2)' }}>
              <input type="checkbox" checked={value === v} onChange={() => onChange(value === v ? '' : v)} className="w-4 h-4 rounded" />
              <span className="flex-1 min-w-0 truncate">{label}</span>
              {count != null && <span className="text-xs tabular" style={{ color: 'var(--text-3)' }}>{count}</span>}
            </label>
          </li>
        ))}
      </ul>
    </fieldset>
  )
}

export default function Jobs() {
  const [searchParams] = useSearchParams()
  const { isCandidate } = useAuth()
  const [jobs, setJobs] = useState([])
  const [loading, setLoading] = useState(true)
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [showFilters, setShowFilters] = useState(false)
  const [categories, setCategories] = useState([])
  const [matchById, setMatchById] = useState({})
  const [search, setSearch] = useState(searchParams.get('search') || '')
  const [jobType, setJobType] = useState(searchParams.get('job_type') || '')
  const [workMode, setWorkMode] = useState(searchParams.get('work_mode') || '')
  const [expLevel, setExpLevel] = useState(searchParams.get('experience_level') || '')
  const [category, setCategory] = useState(searchParams.get('category') || '')
  const debSearch = useDebounce(search, 400)
  const totalPages = Math.ceil(total / PAGE_SIZE)
  const hasFilters = debSearch || jobType || workMode || expLevel || category

  // Category list with counts, taken from the live listings.
  useEffect(() => {
    jobsAPI.list({ page_size: 100 }).then(({ data }) => {
      const counts = {}
      ;(data.results || []).forEach((j) => { if (j.category) counts[j.category] = (counts[j.category] || 0) + 1 })
      setCategories(Object.entries(counts).sort((a, b) => a[0].localeCompare(b[0])).map(([c, n]) => [c, c, n]))
    }).catch(() => {})
  }, [])

  useEffect(() => {
    if (!isCandidate) return
    matchingAPI.matchedJobs({ top: 50, min_score: 0 })
      .then(({ data }) => setMatchById(Object.fromEntries((data.results || []).map((m) => [m.id, m]))))
      .catch(() => {})
  }, [isCandidate])

  const fetchJobs = useCallback(() => {
    setLoading(true)
    const p = { page, page_size: PAGE_SIZE }
    if (debSearch) p.search = debSearch
    if (jobType) p.job_type = jobType
    if (workMode) p.work_mode = workMode
    if (expLevel) p.experience_level = expLevel
    if (category) p.category = category
    jobsAPI.list(p)
      .then(({ data }) => { setJobs(data.results || []); setTotal(data.count || 0) })
      .catch(() => setJobs([]))
      .finally(() => setLoading(false))
  }, [page, debSearch, jobType, workMode, expLevel, category])

  // Links to /jobs?category=... (footer, home page, navbar) change the URL
  // without remounting this page, so copy the URL filters into state each time.
  useEffect(() => {
    setSearch(searchParams.get('search') || '')
    setJobType(searchParams.get('job_type') || '')
    setWorkMode(searchParams.get('work_mode') || '')
    setExpLevel(searchParams.get('experience_level') || '')
    setCategory(searchParams.get('category') || '')
    setPage(1)
  }, [searchParams])

  useEffect(() => { fetchJobs() }, [fetchJobs])
  useEffect(() => { setPage(1) }, [debSearch, jobType, workMode, expLevel, category])
  const clear = () => { setSearch(''); setJobType(''); setWorkMode(''); setExpLevel(''); setCategory(''); setPage(1) }

  return (
    <div>
      <header className="hero-band">
        <div className="page-container pt-14 pb-12 sm:pt-20 sm:pb-16">
          <h1 className="display-title">Browse all jobs</h1>
          <p className="mt-4 text-lg sm:text-xl" style={{ color: 'var(--text-2)' }}>
            {total ? <><span className="tabular">{total}</span> live {total === 1 ? 'role' : 'roles'}. Filter by industry, type, work mode or level.</> : 'Filter by industry, type, work mode or level.'}
          </p>
        </div>
      </header>

      <div className="page-container py-8 sm:py-10">
        <div className="grid lg:grid-cols-[260px_minmax(0,1fr)] gap-6 lg:gap-8 items-start">
          {/* Sidebar */}
          <aside aria-label="Job filters">
            <div className="relative mb-4">
              <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 pointer-events-none" style={{ color: 'var(--text-3)' }} aria-hidden="true" />
              <input value={search} onChange={(e) => setSearch(e.target.value)} aria-label="Search jobs"
                placeholder="Search jobs" className="input" style={{ paddingLeft: '2.4rem', paddingRight: search ? '2.2rem' : undefined }} />
              {search && (
                <button onClick={() => setSearch('')} className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 rounded-md hover:bg-surface-3" aria-label="Clear search" style={{ color: 'var(--text-3)' }}>
                  <X className="w-3.5 h-3.5" aria-hidden="true" />
                </button>
              )}
            </div>

            <button type="button" onClick={() => setShowFilters((s) => !s)} aria-expanded={showFilters} aria-controls="filter-groups"
              className="btn-secondary w-full lg:hidden mb-4">
              <SlidersHorizontal className="w-4 h-4" aria-hidden="true" /> {showFilters ? 'Hide filters' : 'Show filters'}
              {hasFilters && <span className="w-2 h-2 rounded-full" style={{ background: 'var(--primary)' }} aria-label="Filters active" />}
            </button>

            <div id="filter-groups" className={`${showFilters ? 'block' : 'hidden'} lg:block`}>
              {categories.length > 0 && <FilterGroup title="Categories" options={categories} value={category} onChange={setCategory} />}
              <FilterGroup title="Job type" options={JOB_TYPES} value={jobType} onChange={setJobType} />
              <FilterGroup title="Work mode" options={WORK_MODES} value={workMode} onChange={setWorkMode} />
              <FilterGroup title="Experience" options={EXP_LEVELS} value={expLevel} onChange={setExpLevel} />
              {hasFilters && (
                <button onClick={clear} className="text-sm font-medium mb-6" style={{ color: 'var(--primary-text)' }}>Clear all filters</button>
              )}
            </div>
          </aside>

          {/* Results */}
          <section aria-label="Job results" aria-live="polite" aria-busy={loading} className="min-w-0">
            {loading ? (
              <div className="space-y-3">{Array(5).fill(0).map((_, i) => <div key={i} className="skeleton h-[112px]" aria-hidden="true" />)}</div>
            ) : jobs.length === 0 ? (
              <div className="card p-12 text-center">
                <Briefcase className="w-8 h-8 mx-auto mb-3" style={{ color: 'var(--text-3)' }} aria-hidden="true" />
                <h2 className="font-semibold text-lg mb-1" style={{ color: 'var(--text-1)' }}>No jobs found</h2>
                <p className="text-sm mb-5" style={{ color: 'var(--text-2)' }}>Try a different search or clear your filters.</p>
                {hasFilters && <button onClick={clear} className="btn-primary">Clear filters</button>}
              </div>
            ) : (
              <>
                <div className="space-y-3">
                  {jobs.map((job) => <JobCard key={job.id} job={job} match={matchById[job.id]} />)}
                </div>
                {totalPages > 1 && (
                  <nav className="flex items-center justify-center gap-2 mt-8" aria-label="Pagination">
                    <button onClick={() => setPage((p) => p - 1)} disabled={page === 1} className="btn-secondary px-3 disabled:opacity-40" aria-label="Previous page">
                      <ChevronLeft className="w-4 h-4" aria-hidden="true" />
                    </button>
                    <span className="text-sm tabular px-2" style={{ color: 'var(--text-2)' }}>Page {page} of {totalPages}</span>
                    <button onClick={() => setPage((p) => p + 1)} disabled={page === totalPages} className="btn-secondary px-3 disabled:opacity-40" aria-label="Next page">
                      <ChevronRight className="w-4 h-4" aria-hidden="true" />
                    </button>
                  </nav>
                )}
                <p className="text-center text-xs mt-3 tabular" style={{ color: 'var(--text-3)' }}>
                  Showing {(page - 1) * PAGE_SIZE + 1}–{Math.min(page * PAGE_SIZE, total)} of {total} jobs
                </p>
              </>
            )}
          </section>
        </div>
      </div>
    </div>
  )
}
