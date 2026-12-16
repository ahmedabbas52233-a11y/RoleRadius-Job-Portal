import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import OpenToWorkNudge from '../components/OpenToWorkNudge'
import { applicationsAPI, matchingAPI, jobsAPI } from '../services/api'
import JobCard from '../components/JobCard'
import ConfirmDialog from '../components/ConfirmDialog'
import toast from 'react-hot-toast'
import MatchBreakdown from '../components/MatchBreakdown'
import StatusHistoryTimeline from '../components/StatusHistoryTimeline'
import InterviewScheduleList from '../components/InterviewScheduleList'
import { Briefcase, FileText, Zap, Star, Clock, CheckCircle, XCircle, BookmarkCheck, ArrowRight, User, ChevronRight } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

const STATUS_META = {
  pending:        {color:'#aaaaaa',bg:'#2a2a2a',label:'Pending',        Icon:Clock},
  reviewing:      {color:'#93c5fd',bg:'rgba(96,165,250,.14)',label:'Reviewing',      Icon:FileText},
  shortlisted:    {color:'#93c5fd',bg:'rgba(167,139,250,.14)',label:'Shortlisted',    Icon:Star},
  interview:      {color:'#fdba74',bg:'rgba(251,146,60,.14)',label:'Interview',      Icon:Briefcase},
  offered:        {color:'#6ee7b7',bg:'rgba(52,211,153,.14)',label:'Offered 🎉',     Icon:CheckCircle},
  hired:          {color:'#6ee7b7',bg:'rgba(52,211,153,.25)',label:'Hired ✅',       Icon:CheckCircle},
  offer_declined: {color:'#fcd34d',bg:'rgba(251,191,36,.14)',label:'Offer Declined', Icon:XCircle},
  rejected:       {color:'#fca5a5',bg:'rgba(248,113,113,.14)',label:'Rejected',       Icon:XCircle},
  withdrawn:      {color:'#aaaaaa',bg:'#2a2a2a',label:'Withdrawn',      Icon:XCircle},
}
const TABS = ['Applications','AI Matches','Saved Jobs']
// Same set as Application.TERMINAL_STATUSES on the backend
const CONCLUDED = ['hired','offer_declined','rejected','withdrawn']

function ApplicationRow({ app, onWithdraw }) {
  const [open, setOpen] = useState(false)
  const [confirm, setConfirm] = useState(false)
  const [busy, setBusy] = useState(false)
  const meta = STATUS_META[app.status] || STATUS_META.pending
  const { Icon } = meta
  const hasDetail = app.match_breakdown || app.history?.length > 0 || app.interview_rounds?.length > 0
  // Older applications may have no stored score, so fall back to the live one
  const score = app.match_score ?? app.match_breakdown?.score
  const isOffer = app.status === 'offered'
  const canWithdraw = !CONCLUDED.includes(app.status)

  const withdraw = async () => {
    setBusy(true)
    try {
      const { data } = await applicationsAPI.withdraw(app.id)
      toast.success(data?.detail || 'Application withdrawn.')
      setConfirm(false)
      onWithdraw()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Could not withdraw this application.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card p-4">
      <div className="flex items-center gap-4">
        <div className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0" style={{background:meta.bg}}>
          <Icon className="w-5 h-5" style={{color:meta.color}} aria-hidden="true"/>
        </div>
        <div className="flex-1 min-w-0">
          <p className="font-semibold truncate" style={{color:'var(--text-1)'}}>{app.job?.title}</p>
          <p className="text-sm truncate" style={{color:'var(--text-3)'}}>{app.job?.company_name}</p>
        </div>
        <div className="flex flex-col items-end gap-1.5 flex-shrink-0">
          <span className="badge text-xs" style={{background:meta.bg,color:meta.color}}>{meta.label}</span>
          {score!=null && (
            <span className="flex items-center gap-1 text-xs font-bold px-2 py-0.5 rounded-lg" style={{background:'var(--primary-light)',color:'var(--primary-text)'}}>
              <Zap className="w-3 h-3" aria-hidden="true"/>{Math.round(score)}%
            </span>
          )}
          <span className="text-xs" style={{color:'var(--text-3)'}}>{formatDistanceToNow(new Date(app.applied_at),{addSuffix:true})}</span>
        </div>
      </div>
      <div className="flex items-center justify-between gap-3 mt-3 flex-wrap">
      {hasDetail ? (
          <button onClick={()=>setOpen(!open)} className="flex items-center gap-1 text-xs font-semibold transition-colors min-h-[24px]" style={{color:'var(--primary-text)'}} aria-expanded={open}>
            {open ? 'Hide details' : 'Show match details & history'} <ChevronRight className={`w-3.5 h-3.5 transition-transform ${open?'rotate-90':''}`} aria-hidden="true"/>
          </button>
      ) : <span />}
        {canWithdraw && (
          <button type="button" onClick={()=>setConfirm(true)} className="text-xs font-semibold hover:underline tap-target px-1" style={{color:'var(--text-3)'}}>
            {isOffer ? 'Decline offer' : 'Withdraw'}
          </button>
        )}
      </div>
      {hasDetail && open && (
            <div className="mt-3 pt-3 border-t space-y-3 animate-fade-up" style={{borderColor:'var(--border)'}}>
              <MatchBreakdown breakdown={app.match_breakdown} />
              <InterviewScheduleList rounds={app.interview_rounds} />
              <StatusHistoryTimeline history={app.history} />
            </div>
      )}
      <ConfirmDialog open={confirm} danger loading={busy}
        title={isOffer ? 'Decline this offer?' : 'Withdraw this application?'}
        message={`${app.job?.title} at ${app.job?.company_name}. The recruiter will see that you ${isOffer ? 'declined the offer' : 'withdrew'}. This can't be undone.`}
        confirmLabel={isOffer ? 'Decline offer' : 'Withdraw'}
        onConfirm={withdraw} onCancel={()=>setConfirm(false)} />
    </div>
  )
}

export default function CandidateDashboard() {
  const { user, profile, refreshProfile } = useAuth()
  const [tab, setTab]       = useState('Applications')
  const [apps, setApps]     = useState([])
  const [matches, setMatches] = useState([])
  const [saved, setSaved]   = useState([])
  const [stats, setStats]   = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(()=>{
    Promise.allSettled([
      applicationsAPI.myApplications(),
      applicationsAPI.candidateStats(),
      matchingAPI.matchedJobs({top:6}),
      jobsAPI.savedJobs(),
    ]).then(([a,s,m,sv])=>{
      if (a.status==='fulfilled') setApps(a.value.data.results||[])
      if (s.status==='fulfilled') setStats(s.value.data)
      if (m.status==='fulfilled') setMatches(m.value.data.results||[])
      if (sv.status==='fulfilled') setSaved(sv.value.data.results||[])
    }).finally(()=>setLoading(false))
  },[])

  // After a withdrawal, reload the list and the counts at the top
  const reloadApps = () => {
    applicationsAPI.myApplications().then(({data})=>setApps(data.results||[])).catch(()=>{})
    applicationsAPI.candidateStats().then(({data})=>setStats(data)).catch(()=>{})
  }

  const STAT_CARDS = [
    {label:'Applied',     v:stats?.total_applications??'—',          color:'#f06ba8',bg:'rgba(96,165,250,.10)'},
    {label:'Reviewing',   v:stats?.status_breakdown?.reviewing??'—', color:'#f06ba8',bg:'rgba(96,165,250,.14)'},
    {label:'Shortlisted', v:stats?.status_breakdown?.shortlisted??'—',color:'#93c5fd',bg:'rgba(167,139,250,.14)'},
    {label:'Offers',      v:stats?.status_breakdown?.offered??'—',   color:'#34d399',bg:'rgba(52,211,153,.14)'},
  ]

  return (
    <div style={{background:'var(--surface-2)',minHeight:'100vh'}}>
      <div style={{background:'linear-gradient(180deg,#202020,#1c1c1c)',padding:'32px 0 80px'}}>
        <div className="page-container">
          <div className="flex items-start justify-between gap-4 flex-wrap">
            <div>
              <p className="text-sm font-semibold mb-1" style={{color:'var(--primary-text)'}}>Welcome back 👋</p>
              <h1 className="font-extrabold text-white" style={{fontSize:'clamp(1.5rem,4vw,2rem)',letterSpacing:'-.02em'}}>{user?.full_name}</h1>
              <p className="text-sm mt-1" style={{color:'rgba(255,255,255,.6)'}}>{profile?.headline||'Complete your profile to get AI matches'}</p>
            </div>
            <div className="flex gap-2">
              <Link to="/profile" className="btn-ghost text-white text-sm border" style={{borderColor:'rgba(255,255,255,.2)',background:'rgba(255,255,255,.1)'}}>
                <User className="w-4 h-4" aria-hidden="true"/> Edit Profile
              </Link>
              <Link to="/jobs" className="btn-primary text-sm" style={{background:'rgba(255,255,255,.15)',boxShadow:'none'}}>
                Browse Jobs <ArrowRight className="w-4 h-4" aria-hidden="true"/>
              </Link>
            </div>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-8">
            {STAT_CARDS.map(({label,v,color})=>(
              <div key={label} className="card p-4" style={{borderColor:'transparent'}}>
                <p className="text-2xl font-extrabold mb-0.5" style={{color}}>{v}</p>
                <p className="text-xs font-semibold" style={{color:'var(--text-2)'}}>{label}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="page-container" style={{marginTop:'-40px',paddingBottom:'40px'}}>
        <OpenToWorkNudge visibility={profile?.visibility} onEnabled={refreshProfile} />
        <div className="flex gap-1 mb-6 p-1 rounded-xl w-full sm:w-auto inline-flex" style={{background:'var(--surface)',border:'1px solid var(--border)',display:'inline-flex'}} role="tablist">
          {TABS.map(t=>(
            <button key={t} onClick={()=>setTab(t)} role="tab" aria-selected={tab===t}
              className="px-4 py-2 rounded-lg text-sm font-semibold transition-all"
              style={tab===t ? {background:'var(--primary)',color:'white',boxShadow:'0 2px 8px rgba(0,0,0,.25)'} : {color:'var(--text-2)'}}>
              {t}
            </button>
          ))}
        </div>

        {tab==='Applications' && (
          loading ? (
            <div className="space-y-3">{Array(4).fill(0).map((_,i)=><div key={i} className="skeleton h-24 rounded-2xl" aria-hidden="true"/>)}</div>
          ) : apps.length===0 ? (
            <div className="card p-14 text-center">
              <Briefcase className="w-12 h-12 mx-auto mb-3" style={{color:'var(--text-3)'}} aria-hidden="true"/>
              <p className="font-semibold mb-4" style={{color:'var(--text-2)'}}>No applications yet</p>
              <Link to="/jobs" className="btn-primary">Browse Jobs</Link>
            </div>
          ) : (
            <div className="space-y-3">
              {apps.map(app => <ApplicationRow key={app.id} app={app} onWithdraw={reloadApps} />)}
            </div>
          )
        )}

        {tab==='AI Matches' && (
          matches.length===0 ? (
            <div className="card p-14 text-center">
              <Zap className="w-12 h-12 mx-auto mb-3" style={{color:'var(--text-3)'}} aria-hidden="true"/>
              <p className="font-semibold mb-2" style={{color:'var(--text-2)'}}>No matches yet</p>
              <p className="text-sm mb-5" style={{color:'var(--text-3)'}}>Upload your CV and add skills to get AI-ranked job recommendations.</p>
              <Link to="/profile" className="btn-primary">Complete Profile</Link>
            </div>
          ) : (
            <div className="space-y-3">{matches.map(job=><JobCard key={job.id} job={job} showBreakdown/>)}</div>
          )
        )}

        {tab==='Saved Jobs' && (
          saved.length===0 ? (
            <div className="card p-14 text-center">
              <BookmarkCheck className="w-12 h-12 mx-auto mb-3" style={{color:'var(--text-3)'}} aria-hidden="true"/>
              <p className="font-semibold mb-4" style={{color:'var(--text-2)'}}>No saved jobs yet</p>
              <Link to="/jobs" className="btn-primary">Browse Jobs</Link>
            </div>
          ) : (
            <div className="space-y-3">{saved.map(s=><JobCard key={s.id} job={{...(s.job||s), is_saved:true}}/>)}</div>
          )
        )}
      </div>
    </div>
  )
}
