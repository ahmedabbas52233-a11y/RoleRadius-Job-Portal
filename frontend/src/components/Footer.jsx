import { Link } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { Wordmark } from './Navbar'

const CATEGORIES = ['Software Engineering', 'Data Science', 'Design & UX', 'Healthcare Technology', 'Finance & Fintech', 'Legal Services', 'Charity & Non-profit']
const TYPES = [['full_time', 'Full-time'], ['part_time', 'Part-time'], ['contract', 'Contract'], ['freelance', 'Freelance'], ['internship', 'Internship']]
const MODES = [['remote', 'Remote'], ['hybrid', 'Hybrid'], ['onsite', 'On-site']]

function Column({ title, children }) {
  return (
    <div>
      <h2 className="text-[15px] font-medium mb-3" style={{ color: 'var(--text-1)' }}>{title}</h2>
      <ul className="space-y-2 text-sm" style={{ color: 'var(--text-2)' }}>{children}</ul>
    </div>
  )
}

export default function Footer() {
  const { isAuthenticated, isCandidate, isRecruiter } = useAuth()
  const account = isCandidate
    ? [['/dashboard', 'Dashboard'], ['/profile', 'My profile']]
    : isRecruiter
      ? [['/recruiter/dashboard', 'Dashboard'], ['/recruiter/post-job', 'Post a job'], ['/recruiter/talent', 'Find talent']]
      : [['/register', 'Create account'], ['/login', 'Sign in']]

  return (
    <footer className="border-t" style={{ borderColor: '#262626', background: '#1c1c1c' }}>
      <div className="page-container pt-12 pb-8">
        <div className="grid gap-10 sm:grid-cols-2 lg:grid-cols-[1.4fr_1fr_1fr_1fr_1fr]">
          <div>
            <Link to="/" aria-label="RoleRadius home"><Wordmark /></Link>
            <p className="text-sm mt-3 max-w-xs" style={{ color: 'var(--text-2)' }}>
              A job portal that scores every job against your CV and shows the reasons.
            </p>
          </div>
          <Column title="Job categories">
            {CATEGORIES.map((c) => <li key={c}><Link to={`/jobs?category=${encodeURIComponent(c)}`} className="hover:text-white">{c}</Link></li>)}
          </Column>
          <Column title="Job types">
            {TYPES.map(([v, l]) => <li key={v}><Link to={`/jobs?job_type=${v}`} className="hover:text-white">{l}</Link></li>)}
          </Column>
          <Column title="Work mode">
            {MODES.map(([v, l]) => <li key={v}><Link to={`/jobs?work_mode=${v}`} className="hover:text-white">{l}</Link></li>)}
          </Column>
          <Column title={isAuthenticated ? 'Your account' : 'Get started'}>
            {account.map(([to, l]) => <li key={to}><Link to={to} className="hover:text-white">{l}</Link></li>)}
          </Column>
        </div>
        <div className="mt-12 pt-6 border-t flex flex-col sm:flex-row justify-between gap-3 text-sm" style={{ borderColor: '#2e2e2e', color: 'var(--text-3)' }}>
          <p>© {new Date().getFullYear()} RoleRadius. Final-year computing project.</p>
          <p>Design based on the Jobhub Framer template.</p>
        </div>
      </div>
    </footer>
  )
}
