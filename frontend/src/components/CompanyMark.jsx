// Square company tile: the logo when there is one, otherwise initials on a
// colour picked from the company name so each company keeps the same tile.
// Dark enough that white initials pass WCAG AA (4.8:1 or more)
const TILE_COLOURS = ['#c8246f', '#2563eb', '#047857', '#b45309', '#7c3aed', '#0e7490', '#dc2626', '#0f766e', '#c2410c', '#4f46e5']

function colourFor(name = '') {
  let h = 0
  for (let i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) >>> 0
  return TILE_COLOURS[h % TILE_COLOURS.length]
}

function initials(name = '') {
  const words = name.replace(/[^A-Za-z0-9 ]/g, ' ').split(/\s+/).filter(Boolean)
  return ((words[0]?.[0] || '') + (words[1]?.[0] || '')).toUpperCase() || '?'
}

export default function CompanyMark({ name, logo, size = 48 }) {
  const style = { width: size, height: size, borderRadius: Math.round(size * 0.22), flexShrink: 0 }
  if (logo) {
    return (
      <span className="flex items-center justify-center overflow-hidden bg-white" style={style}>
        <img src={logo} alt="" loading="lazy" decoding="async" className="w-full h-full object-contain" />
      </span>
    )
  }
  return (
    <span aria-hidden="true" className="flex items-center justify-center font-bold text-white"
      style={{ ...style, background: colourFor(name), fontSize: Math.round(size * 0.36), letterSpacing: '-.02em' }}>
      {initials(name)}
    </span>
  )
}
