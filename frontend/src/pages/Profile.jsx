import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { authAPI } from '../services/api'
import { Upload, Plus, X, Save, CheckCircle, AlertTriangle, Trash2 } from 'lucide-react'
import toast from 'react-hot-toast'
import { JOB_TYPE_LABEL } from '../utils/format'

const SKILL_SUGGESTIONS = ['Python','JavaScript','React','Django','TypeScript','Node.js','PostgreSQL','Docker','AWS','Machine Learning','SQL','Git','Figma','Product Management','Marketing','Data Analysis']

export default function Profile() {
  const { user, profile, refreshProfile, isCandidate, isRecruiter, clearSession } = useAuth()
  const navigate = useNavigate()
  const [form, setForm]       = useState({})
  const [skills, setSkills]   = useState([])
  const [skillInput, setSkillInput] = useState('')
  const [saving, setSaving]   = useState(false)
  const [saved, setSaved]     = useState(false)
  const [cvFile, setCvFile]   = useState(null)
  const [uploading, setUploading] = useState(false)
  const [loading, setLoading] = useState(true)
  const [deleteOpen, setDeleteOpen]       = useState(false)
  const [deletePassword, setDeletePassword] = useState('')
  const [deleting, setDeleting]           = useState(false)
  const [deleteError, setDeleteError]     = useState('')

  useEffect(() => {
    if (!user) return
    const fetchProfile = isCandidate ? authAPI.getCandidateProfile() : authAPI.getRecruiterProfile()
    fetchProfile.then(({ data }) => { setForm(data); if (isCandidate) setSkills(data.skills || []) })
      .catch(() => {}).finally(() => setLoading(false))
  }, [user, isCandidate])

  const handleSave = async (e) => {
    e.preventDefault(); setSaving(true); setSaved(false)
    try {
      const payload = isCandidate ? { ...form, skills } : form
      if (isCandidate) await authAPI.updateCandidateProfile(payload)
      else await authAPI.updateRecruiterProfile(payload)
      setSaved(true); refreshProfile(); toast.success('Profile saved!')
      setTimeout(() => setSaved(false), 3000)
    } catch (err) {
      // Show the server's message (e.g. salary range problems) instead of a generic one
      const data = err.response?.data
      const first = data && typeof data === 'object' ? Object.values(data)[0] : null
      toast.error(Array.isArray(first) ? first[0] : (data?.detail || 'Could not save profile'))
    }
    finally { setSaving(false) }
  }

  const addSkill = (skill) => {
    const t = skill.trim()
    if (t && !skills.includes(t)) setSkills(s => [...s, t])
    setSkillInput('')
  }
  const removeSkill = (skill) => setSkills(s => s.filter(sk => sk !== skill))

  const handleCvUpload = async () => {
    if (!cvFile) return
    setUploading(true)
    try { await authAPI.uploadCV(cvFile); toast.success('CV uploaded and indexed for AI matching!'); setCvFile(null); refreshProfile() }
    catch (err) { toast.error(err.response?.data?.detail || 'Upload failed') }
    finally { setUploading(false) }
  }

  const handleDeleteAccount = async () => {
    setDeleting(true); setDeleteError('')
    try {
      await authAPI.deleteAccount(deletePassword)
      toast.success('Account deleted. We\u2019re sorry to see you go.')
      clearSession()
      navigate('/')
    } catch (err) {
      setDeleteError(err.response?.data?.password || 'Could not delete account.')
    } finally {
      setDeleting(false)
    }
  }

  if (loading) return (
    <div className="page-container py-10 flex justify-center" style={{background:'var(--surface-2)'}}>
      <div className="w-8 h-8 border-4 rounded-full animate-spin" style={{borderColor:'var(--primary-light)',borderTopColor:'var(--primary)'}}/>
    </div>
  )

  return (
    <div style={{background:'var(--surface-2)',minHeight:'100vh'}}>
      <div className="page-container py-6 sm:py-8 max-w-2xl mx-auto">
        <div className="mb-6">
          <h1 className="page-title">My Profile</h1>
          <p className="text-sm mt-1" style={{color:'var(--text-2)'}}>
            {isCandidate ? 'Keep your profile up to date for better AI matching' : 'Update your company information'}
          </p>
        </div>

        <form onSubmit={handleSave} className="space-y-5">
          <div className="card p-5 flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl flex items-center justify-center flex-shrink-0 text-white font-bold text-xl" style={{background:'var(--primary)'}}>
              {user?.full_name?.[0]?.toUpperCase()}
            </div>
            <div>
              <p className="font-semibold" style={{color:'var(--text-1)'}}>{user?.full_name}</p>
              <p className="text-sm" style={{color:'var(--text-3)'}}>{user?.email}</p>
              <span className="badge mt-1" style={user?.is_email_verified ? {background:'rgba(52,211,153,.14)',color:'#6ee7b7'} : {background:'rgba(251,191,36,.14)',color:'#fcd34d'}}>
                {user?.is_email_verified ? '✓ Email verified' : '⚠ Email not verified'}
              </span>
            </div>
          </div>

          {isCandidate && (
            <>
              <div className="card p-5 space-y-4">
                <h2 className="font-semibold" style={{color:'var(--text-1)'}}>Professional Details</h2>
                <div>
                  <label htmlFor="f-headline" className="label">Headline</label>
                  <input id="f-headline" value={form.headline || ''} onChange={e => setForm(f => ({...f, headline: e.target.value}))} className="input" placeholder="e.g. Full-Stack Developer | React & Django" />
                </div>
                <div>
                  <label htmlFor="f-bio" className="label">Bio</label>
                  <textarea id="f-bio" value={form.bio || ''} onChange={e => setForm(f => ({...f, bio: e.target.value}))} className="input h-24 resize-none" placeholder="Tell recruiters about yourself..." />
                </div>
                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label htmlFor="f-location" className="label">Location</label>
                    <input id="f-location" value={form.location || ''} onChange={e => setForm(f => ({...f, location: e.target.value}))} className="input" placeholder="e.g. London, UK" />
                  </div>
                  <div>
                    <label htmlFor="f-years-of-experience" className="label">Years of Experience</label>
                    <input id="f-years-of-experience" type="number" min="0" max="50" value={form.experience_years || 0} onChange={e => setForm(f => ({...f, experience_years: parseInt(e.target.value) || 0}))} className="input" />
                  </div>
                </div>
                <fieldset>
                  <legend className="label">Job types you want</legend>
                  <div className="flex flex-wrap gap-2">
                    {Object.entries(JOB_TYPE_LABEL).map(([code, label]) => {
                      const on = (form.desired_job_types || []).includes(code)
                      return (
                        <button key={code} type="button" aria-pressed={on}
                          onClick={() => setForm(f => {
                            const cur = f.desired_job_types || []
                            return { ...f, desired_job_types: on ? cur.filter(c => c !== code) : [...cur, code] }
                          })}
                          className={`badge ${on ? 'badge-purple' : 'badge-gray'} px-3 py-1.5 text-sm cursor-pointer`}>
                          {on ? '✓ ' : '+ '}{label}
                        </button>
                      )
                    })}
                  </div>
                </fieldset>
                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label htmlFor="sal-min" className="label">Desired salary from (£ a year)</label>
                    <input id="sal-min" type="number" min="0" step="1000" placeholder="e.g. 40000"
                      value={form.desired_salary_min ?? ''}
                      onChange={e => setForm(f => ({...f, desired_salary_min: e.target.value === '' ? null : parseInt(e.target.value, 10)}))}
                      className="input" />
                  </div>
                  <div>
                    <label htmlFor="sal-max" className="label">Desired salary to (£ a year)</label>
                    <input id="sal-max" type="number" min="0" step="1000" placeholder="e.g. 55000"
                      value={form.desired_salary_max ?? ''}
                      onChange={e => setForm(f => ({...f, desired_salary_max: e.target.value === '' ? null : parseInt(e.target.value, 10)}))}
                      className="input" />
                  </div>
                </div>
                <div>
                  <p id="visibility-label" className="label">Visibility to recruiters</p>
                  <div className="space-y-2" role="radiogroup" aria-labelledby="visibility-label">
                    {[
                      { value: 'actively_looking', title: 'Actively looking', desc: 'Show up first in searches; recruiters know you want to hear from them.' },
                      { value: 'open_to_offers',   title: 'Open to offers',   desc: 'Visible to recruiters, but not actively searching yourself.' },
                      { value: 'not_visible',      title: 'Not visible',     desc: 'Hidden from recruiter search and talent sourcing entirely.' },
                    ].map((opt) => (
                      <label key={opt.value} className="flex items-start gap-3 p-3 rounded-xl cursor-pointer transition-colors"
                        style={{ background: form.visibility === opt.value ? 'var(--primary-light)' : 'var(--surface-2)', border: form.visibility === opt.value ? '1px solid var(--primary)' : '1px solid transparent' }}>
                        <input
                          type="radio" name="visibility" value={opt.value}
                          checked={form.visibility === opt.value}
                          onChange={() => setForm(f => ({ ...f, visibility: opt.value }))}
                          className="w-4 h-4 mt-0.5" style={{ accentColor: 'var(--primary)' }}
                        />
                        <div>
                          <p className="text-sm font-semibold" style={{ color: 'var(--text-1)' }}>{opt.title}</p>
                          <p className="text-xs" style={{ color: 'var(--text-3)' }}>{opt.desc}</p>
                        </div>
                      </label>
                    ))}
                  </div>
                </div>
              </div>

              <div className="card p-5">
                <h2 className="font-semibold mb-3" style={{color:'var(--text-1)'}}>Skills</h2>
                <div className="flex flex-wrap gap-2 mb-3">
                  {skills.map(skill => (
                    <span key={skill} className="flex items-center gap-1 px-3 py-1.5 rounded-xl text-sm font-medium" style={{background:'var(--primary-light)',color:'var(--primary-text)',border:'1px solid rgba(0,0,0,.25)'}}>
                      {skill}
                      <button type="button" onClick={() => removeSkill(skill)} className="hover:text-red-500 transition-colors tap-target -my-1 -mr-1.5" aria-label={`Remove ${skill}`}>
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </span>
                  ))}
                </div>
                <div className="flex gap-2">
                  <input value={skillInput} onChange={e => setSkillInput(e.target.value)}
                    onKeyDown={e => { if (e.key === 'Enter') { e.preventDefault(); addSkill(skillInput) } }}
                    className="input flex-1" placeholder="Add a skill (Enter to add)" />
                  <button type="button" onClick={() => addSkill(skillInput)} className="btn-secondary px-3" aria-label="Add skill">
                    <Plus className="w-4 h-4" aria-hidden="true" />
                  </button>
                </div>
                <div className="flex flex-wrap gap-1.5 mt-3">
                  <p className="w-full text-xs mb-1" style={{color:'var(--text-3)'}}>Quick add:</p>
                  {SKILL_SUGGESTIONS.filter(s => !skills.includes(s)).slice(0, 8).map(s => (
                    <button key={s} type="button" onClick={() => addSkill(s)} className="text-xs px-2.5 py-1 rounded-lg transition-colors" style={{background:'var(--surface-2)',color:'var(--text-2)',border:'1px solid var(--border)'}}>
                      + {s}
                    </button>
                  ))}
                </div>
              </div>

              <div className="card p-5">
                <h2 className="font-semibold mb-1" style={{color:'var(--text-1)'}}>CV / Resume</h2>
                <p className="text-xs mb-4" style={{color:'var(--text-3)'}}>Upload your CV to improve AI match accuracy. PDF, DOCX, or TXT. Max 5 MB.</p>
                {profile?.cv && (
                  <div className="flex items-center gap-2 mb-3 p-3 rounded-xl text-sm" style={{background:'rgba(52,211,153,.14)',color:'#6ee7b7',border:'1px solid #a7f3d0'}}>
                    <CheckCircle className="w-4 h-4 flex-shrink-0" aria-hidden="true" />
                    CV uploaded and indexed for matching
                  </div>
                )}
                <div className="flex flex-col sm:flex-row gap-2">
                  <label className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl cursor-pointer transition-all text-sm" style={{border:'2px dashed var(--border)',color:'var(--text-3)'}}>
                    <Upload className="w-4 h-4" aria-hidden="true" />
                    {cvFile ? cvFile.name : 'Choose file…'}
                    <input type="file" accept=".pdf,.docx,.txt" className="sr-only" onChange={e => setCvFile(e.target.files?.[0] || null)} aria-label="Upload CV file" />
                  </label>
                  {cvFile && (
                    <button type="button" onClick={handleCvUpload} disabled={uploading} className="btn-primary whitespace-nowrap">
                      {uploading ? 'Uploading…' : 'Upload CV'}
                    </button>
                  )}
                </div>
              </div>
            </>
          )}

          {isRecruiter && (
            <div className="card p-5 space-y-4">
              <h2 className="font-semibold" style={{color:'var(--text-1)'}}>Company Details</h2>
              <div>
                <label htmlFor="f-company-name" className="label">Company Name</label>
                <input id="f-company-name" value={form.company_name || ''} onChange={e => setForm(f => ({...f, company_name: e.target.value}))} className="input" placeholder="e.g. TechCorp Solutions" />
              </div>
              <div>
                <label htmlFor="f-industry" className="label">Industry</label>
                <input id="f-industry" value={form.industry || ''} onChange={e => setForm(f => ({...f, industry: e.target.value}))} className="input" placeholder="e.g. Software / Technology" />
              </div>
              <div>
                <label htmlFor="f-company-description" className="label">Company Description</label>
                <textarea id="f-company-description" value={form.company_description || ''} onChange={e => setForm(f => ({...f, company_description: e.target.value}))} className="input h-24 resize-none" placeholder="Describe your company..." />
              </div>
              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="f-location-2" className="label">Location</label>
                  <input id="f-location-2" value={form.location || ''} onChange={e => setForm(f => ({...f, location: e.target.value}))} className="input" placeholder="e.g. London, UK" />
                </div>
                <div>
                  <label htmlFor="f-company-size" className="label">Company Size</label>
                  <select id="f-company-size" value={form.company_size || ''} onChange={e => setForm(f => ({...f, company_size: e.target.value}))} className="input">
                    <option value="">Select size</option>
                    {['1-10','11-50','51-200','201-1000','1001-5000','5000+'].map(s => <option key={s} value={s}>{s} employees</option>)}
                  </select>
                </div>
              </div>
            </div>
          )}

          <button type="submit" disabled={saving} className="btn-primary w-full sm:w-auto justify-center">
            {saving ? (
              <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"/>Saving…</span>
            ) : saved ? (
              <span className="flex items-center gap-2"><CheckCircle className="w-4 h-4" /> Saved!</span>
            ) : (
              <span className="flex items-center gap-2"><Save className="w-4 h-4" /> Save Profile</span>
            )}
          </button>
        </form>

        <div className="card p-5 mt-8" style={{ borderColor: 'rgba(248,113,113,.3)' }}>
          <h2 className="flex items-center gap-2 font-semibold mb-1" style={{ color: '#fca5a5' }}>
            <AlertTriangle className="w-4 h-4" aria-hidden="true" /> Danger Zone
          </h2>
          <p className="text-sm mb-4" style={{ color: 'var(--text-2)' }}>
            Permanently delete your account and all associated data.
            {isRecruiter && ' This will also delete every job you\u2019ve posted and all applications to them.'}
            {' '}This cannot be undone.
          </p>
          <button type="button" onClick={() => setDeleteOpen(true)} className="btn-danger">
            <Trash2 className="w-4 h-4" aria-hidden="true" /> Delete My Account
          </button>
        </div>
      </div>

      {deleteOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4" style={{ background: 'rgba(15,14,23,.6)', backdropFilter: 'blur(8px)' }} role="dialog" aria-modal="true" aria-labelledby="delete-account-title">
          <div className="bg-surface rounded-3xl shadow-2xl w-full max-w-md p-6 animate-scale-in" style={{ border: '1px solid var(--border)' }}>
            <h2 id="delete-account-title" className="flex items-center gap-2 font-bold mb-2" style={{ color: '#fca5a5' }}>
              <AlertTriangle className="w-5 h-5" aria-hidden="true" /> Delete your account?
            </h2>
            <p className="text-sm mb-4" style={{ color: 'var(--text-2)' }}>
              This permanently deletes your profile{isCandidate ? ' and every application you\u2019ve submitted' : ', every job you\u2019ve posted, and all applications to them'}.
              Enter your password to confirm.
            </p>
            <label className="label" htmlFor="delete-password">Password</label>
            <input
              id="delete-password" type="password" autoComplete="current-password"
              value={deletePassword}
              onChange={(e) => { setDeletePassword(e.target.value); setDeleteError('') }}
              className="input" placeholder="Your current password"
            />
            {deleteError && <p className="text-xs mt-1.5" style={{ color: '#f87171' }}>{deleteError}</p>}
            <div className="flex gap-3 mt-5">
              <button type="button" onClick={() => { setDeleteOpen(false); setDeletePassword(''); setDeleteError('') }} className="btn-secondary flex-1 justify-center">
                Cancel
              </button>
              <button type="button" onClick={handleDeleteAccount} disabled={deleting || !deletePassword} className="btn-danger flex-1 justify-center">
                {deleting ? (
                  <span className="flex items-center gap-2"><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />Deleting…</span>
                ) : 'Delete Permanently'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
