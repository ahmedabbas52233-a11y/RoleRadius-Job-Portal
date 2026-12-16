import { useState, useEffect } from 'react'
import { Link, useNavigate, useLocation } from 'react-router-dom'
import { Menu, X, User, LogOut, ChevronDown } from 'lucide-react'
import toast from 'react-hot-toast'
import { useAuth } from '../contexts/AuthContext'

export function Wordmark({ className = 'text-[22px]' }) {
  return (
    <span className={`font-bold tracking-[-0.04em] ${className}`} style={{ color: 'var(--text-1)' }}>
      Role<span style={{ color: 'var(--primary-text)' }}>Radius</span>
    </span>
  )
}

export default function Navbar() {
  const { user, isAuthenticated, isCandidate, isRecruiter, logout } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [userMenu, setUserMenu] = useState(false)

  // Close menus on navigation.
  useEffect(() => { setMobileOpen(false); setUserMenu(false) }, [pathname])
  // Escape closes the mobile menu and the account menu (keyboard users)
  useEffect(() => {
    const onKey = (e) => { if (e.key === 'Escape') { setMobileOpen(false); setUserMenu(false) } }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [])

  const handleLogout = async () => {
    await logout()
    toast.success('Signed out')
    navigate('/')
  }

  const links = [
    { to: '/jobs', label: 'Browse Jobs' },
    ...(isCandidate ? [{ to: '/dashboard', label: 'Dashboard' }] : []),
    ...(isRecruiter ? [
      { to: '/recruiter/dashboard', label: 'Dashboard' },
      { to: '/recruiter/talent', label: 'Find Talent' },
      { to: '/recruiter/team', label: 'Team' },
    ] : []),
  ]
  const isActive = (to) => pathname === to || (to !== '/' && pathname.startsWith(to + '/'))

  return (
    <header className="sticky top-0 z-40 glass border-b" style={{ borderColor: '#262626' }}>
      <div className="page-container">
        <div className="flex items-center justify-between h-16 gap-4">
          <Link to="/" aria-label="RoleRadius home"><Wordmark /></Link>

          <nav className="hidden md:flex items-center gap-7" aria-label="Main navigation">
            {links.map(({ to, label }) => (
              <Link key={to} to={to} aria-current={isActive(to) ? 'page' : undefined}
                className="text-[15px] transition-colors hover:text-white"
                style={{ color: isActive(to) ? 'var(--text-1)' : 'var(--text-2)' }}>
                {label}
              </Link>
            ))}
            {isRecruiter && (
              <Link to="/recruiter/post-job" className="text-[15px] font-medium" style={{ color: 'var(--primary-text)' }}>Post a Job</Link>
            )}

            {isAuthenticated ? (
              <div className="relative">
                <button onClick={() => setUserMenu((o) => !o)} aria-expanded={userMenu} aria-haspopup="menu" aria-label="Account menu"
                  className="flex items-center gap-2 py-1 pl-1 pr-2 rounded-full border transition-colors hover:bg-surface-3" style={{ borderColor: 'var(--border)' }}>
                  <span className="w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold text-white" style={{ background: 'var(--primary)' }}>
                    {user?.full_name?.[0]?.toUpperCase()}
                  </span>
                  <span className="text-sm max-w-[110px] truncate" style={{ color: 'var(--text-1)' }}>{user?.full_name?.split(' ')[0]}</span>
                  <ChevronDown className={`w-3.5 h-3.5 transition-transform ${userMenu ? 'rotate-180' : ''}`} style={{ color: 'var(--text-3)' }} aria-hidden="true" />
                </button>
                {userMenu && (
                  <>
                    <div className="fixed inset-0 z-40" onClick={() => setUserMenu(false)} aria-hidden="true" />
                    <div className="absolute right-0 top-full mt-2 w-56 rounded-xl border py-1.5 z-50 animate-scale-in shadow-card-lg" role="menu"
                      style={{ background: 'var(--surface)', borderColor: 'var(--border)' }}>
                      <div className="px-4 py-2 border-b mb-1" style={{ borderColor: 'var(--border)' }}>
                        <p className="text-sm font-medium truncate" style={{ color: 'var(--text-1)' }}>{user?.full_name}</p>
                        <p className="text-xs truncate" style={{ color: 'var(--text-3)' }}>{user?.email}</p>
                      </div>
                      <Link to="/profile" role="menuitem" className="flex items-center gap-2.5 px-4 py-2 text-sm hover:bg-surface-3" style={{ color: 'var(--text-2)' }}>
                        <User className="w-4 h-4" aria-hidden="true" /> My profile
                      </Link>
                      <button onClick={handleLogout} role="menuitem" className="flex items-center gap-2.5 w-full px-4 py-2 text-sm hover:bg-surface-3" style={{ color: '#f87171' }}>
                        <LogOut className="w-4 h-4" aria-hidden="true" /> Sign out
                      </button>
                    </div>
                  </>
                )}
              </div>
            ) : (
              <>
                <Link to="/login" className="text-[15px] hover:text-white" style={{ color: 'var(--text-2)' }}>Sign in</Link>
                <Link to="/register" className="btn-primary">Get started</Link>
              </>
            )}
          </nav>

          <button onClick={() => setMobileOpen((o) => !o)} className="md:hidden btn-ghost p-2"
            aria-expanded={mobileOpen} aria-controls="mobile-menu" aria-label={mobileOpen ? 'Close menu' : 'Open menu'}>
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <nav id="mobile-menu" className="md:hidden border-t animate-fade-up" style={{ borderColor: '#262626', background: 'var(--bg)' }} aria-label="Mobile navigation">
          <div className="page-container py-3 flex flex-col">
            {links.map(({ to, label }) => (
              <Link key={to} to={to} className="py-3 text-base border-b" style={{ borderColor: '#262626', color: isActive(to) ? 'var(--text-1)' : 'var(--text-2)' }}>{label}</Link>
            ))}
            {isRecruiter && <Link to="/recruiter/post-job" className="py-3 text-base border-b" style={{ borderColor: '#262626', color: 'var(--primary-text)' }}>Post a Job</Link>}
            {isAuthenticated ? (
              <>
                <Link to="/profile" className="py-3 text-base border-b" style={{ borderColor: '#262626', color: 'var(--text-2)' }}>My profile</Link>
                <button onClick={handleLogout} className="py-3 text-base text-left" style={{ color: '#f87171' }}>Sign out</button>
              </>
            ) : (
              <div className="flex flex-col gap-2 pt-3">
                <Link to="/login" className="btn-secondary">Sign in</Link>
                <Link to="/register" className="btn-primary">Get started</Link>
              </div>
            )}
          </div>
        </nav>
      )}
    </header>
  )
}
