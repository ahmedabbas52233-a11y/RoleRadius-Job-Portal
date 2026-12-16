import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { Zap, Eye, EyeOff, AlertCircle, Users, Building2, ArrowRight } from 'lucide-react'
import toast from 'react-hot-toast'

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    email: '', password: '', confirm_password: '',
    full_name: '', role: 'candidate', company_name: '',
  })
  const [showPw, setShowPw]   = useState(false)
  const [showPw2, setShowPw2] = useState(false)
  const [loading, setLoading] = useState(false)
  const [errors, setErrors]   = useState({})

  const handle = async e => {
    e.preventDefault(); setErrors({})

    if (form.password !== form.confirm_password) {
      setErrors({ confirm_password: ['Passwords do not match.'] })
      return
    }
    if (form.role === 'recruiter' && !form.company_name.trim()) {
      setErrors({ company_name: ['Company name is required for recruiters.'] })
      return
    }

    setLoading(true)
    try {
      // Only recruiters send a company name
      const payload = { ...form }
      if (payload.role !== 'recruiter') delete payload.company_name
      const user = await register(payload)
      toast.success(`Welcome to RoleRadius, ${user.full_name.split(' ')[0]}! 🎉`)
      navigate(user.role === 'recruiter' ? '/recruiter/dashboard' : '/dashboard')
    } catch (err) {
      const status = err.response?.status
      const data = err.response?.data
      // Field-level validation errors (400) arrive as an object keyed by field name
      if (status === 400 && data && typeof data === 'object') {
        setErrors(data)
        // If the error is for a field this form doesn't show, put it in a toast so it isn't lost
        const shown = ['full_name', 'email', 'password', 'confirm_password', 'non_field_errors', 'detail']
        if (form.role === 'recruiter') shown.push('company_name')
        const hidden = Object.keys(data).find(k => !shown.includes(k))
        if (hidden) {
          const msg = Array.isArray(data[hidden]) ? data[hidden][0] : String(data[hidden])
          toast.error(`${hidden.replace('_', ' ')}: ${msg}`)
        }
      }
      // Everything else used to fail silently -- show a real message instead
      if (!err.response) toast.error('Cannot reach the server. Is the backend running on port 8000?')
      else if (status === 429) toast.error(data?.detail || 'Too many attempts. Please wait a while and try again.')
      else if (status >= 500) toast.error('Server error while creating your account. Check the Django terminal for the traceback (often an unapplied migration).')
      else if (status !== 400 && data?.detail) toast.error(data.detail)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-[calc(100vh-64px)] flex items-center justify-center px-4 py-12"
      style={{background:'linear-gradient(135deg,var(--surface-2),var(--surface-3))'}}>
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <div className="w-14 h-14 rounded-2xl bg-hero-gradient flex items-center justify-center mx-auto mb-4 shadow-btn">
            <Zap className="w-7 h-7 text-white" aria-hidden="true"/>
          </div>
          <h1 className="font-extrabold text-2xl mb-1" style={{color:'var(--text-1)',letterSpacing:'-.02em'}}>Create account</h1>
          <p className="text-sm" style={{color:'var(--text-2)'}}>Join RoleRadius — it&apos;s completely free</p>
        </div>

        <div className="card p-7 shadow-card-md">
          <div className="grid grid-cols-2 gap-2 mb-5 p-1 rounded-xl" style={{background:'var(--surface-2)'}}>
            {[{v:'candidate',Icon:Users,label:'Job Seeker'},{v:'recruiter',Icon:Building2,label:'Recruiter'}].map(({v,Icon,label})=>(
              <button key={v} type="button" onClick={()=>setForm(f=>({...f,role:v}))} aria-pressed={form.role===v}
                className="flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-semibold transition-all"
                style={form.role===v ? {background:'var(--surface)',color:'var(--primary-text)',boxShadow:'0 1px 4px rgba(0,0,0,.08)'} : {color:'var(--text-2)'}}>
                <Icon className="w-4 h-4" aria-hidden="true"/> {label}
              </button>
            ))}
          </div>

          {(errors.non_field_errors || errors.detail) && (
            <div className="flex items-center gap-2 text-sm px-4 py-3 rounded-xl mb-4" role="alert"
              style={{background:'rgba(248,113,113,.10)',color:'#fca5a5',border:'1px solid #fecaca'}}>
              <AlertCircle className="w-4 h-4 flex-shrink-0"/>{errors.non_field_errors?.[0]||errors.detail}
            </div>
          )}

          <form onSubmit={handle} noValidate className="flex flex-col gap-4">
            <div>
              <label htmlFor="name" className="label">Full name</label>
              <input id="name" type="text" required autoComplete="name" placeholder="Jane Smith"
                value={form.full_name} onChange={e=>setForm(f=>({...f,full_name:e.target.value}))}
                className={`input${errors.full_name ? ' input-error' : ''}`} />
              {errors.full_name && <p className="error-msg">{errors.full_name[0]}</p>}
            </div>

            <div>
              <label htmlFor="email" className="label">Email address</label>
              <input id="email" type="email" required autoComplete="off" placeholder="you@example.com"
                value={form.email} onChange={e=>setForm(f=>({...f,email:e.target.value}))}
                className={`input${errors.email ? ' input-error' : ''}`} />
              {errors.email && <p className="error-msg">{errors.email[0]}</p>}
            </div>

            {form.role === 'recruiter' && (
              <div>
                <label htmlFor="company" className="label">Company name</label>
                <input id="company" type="text" required autoComplete="organization" placeholder="e.g. TechCorp Solutions"
                  value={form.company_name} onChange={e=>setForm(f=>({...f,company_name:e.target.value}))}
                  className={`input${errors.company_name ? ' input-error' : ''}`} />
                {errors.company_name && <p className="error-msg">{errors.company_name[0]}</p>}
              </div>
            )}

            <div>
              <label htmlFor="pw" className="label">Password</label>
              <div className="relative">
                <input id="pw" type={showPw?'text':'password'} required autoComplete="new-password" placeholder="8+ characters, not a common password"
                  value={form.password} onChange={e=>setForm(f=>({...f,password:e.target.value}))}
                  className={`input pr-11${errors.password ? ' input-error' : ''}`} />
                <button type="button" onClick={()=>setShowPw(!showPw)} aria-label={showPw?'Hide password':'Show password'}
                  className="absolute right-1.5 top-1/2 -translate-y-1/2 tap-target w-8 h-8 rounded-md" style={{color:'var(--text-3)'}}>
                  {showPw ? <EyeOff className="w-4 h-4"/> : <Eye className="w-4 h-4"/>}
                </button>
              </div>
              {errors.password && <p className="error-msg">{[].concat(errors.password).join(' ')}</p>}
            </div>

            <div>
              <label htmlFor="pw2" className="label">Confirm password</label>
              <div className="relative">
                <input id="pw2" type={showPw2?'text':'password'} required autoComplete="new-password" placeholder="Re-enter your password"
                  value={form.confirm_password} onChange={e=>setForm(f=>({...f,confirm_password:e.target.value}))}
                  className={`input pr-11${errors.confirm_password ? ' input-error' : ''}`} />
                <button type="button" onClick={()=>setShowPw2(!showPw2)} aria-label={showPw2?'Hide password':'Show password'}
                  className="absolute right-1.5 top-1/2 -translate-y-1/2 tap-target w-8 h-8 rounded-md" style={{color:'var(--text-3)'}}>
                  {showPw2 ? <EyeOff className="w-4 h-4"/> : <Eye className="w-4 h-4"/>}
                </button>
              </div>
              {errors.confirm_password && <p className="error-msg">{errors.confirm_password[0]}</p>}
            </div>

            <button type="submit" disabled={loading} className="btn-primary w-full justify-center mt-1">
              {loading
                ? <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"/>Creating…</span>
                : <span className="flex items-center gap-2">Create Free Account <ArrowRight className="w-4 h-4"/></span>}
            </button>
          </form>
        </div>

        <p className="text-center text-sm mt-6" style={{color:'var(--text-2)'}}>
          Already have an account? <Link to="/login" className="font-bold" style={{color:'var(--primary-text)'}}>Sign in →</Link>
        </p>
      </div>
    </div>
  )
}
