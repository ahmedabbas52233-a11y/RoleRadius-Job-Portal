import { useEffect } from 'react'
import { useLocation } from 'react-router-dom'

// React Router keeps the scroll position when the URL changes, so a link
// clicked in the footer would leave the new page scrolled to the bottom.
// Jump to the top whenever the path or query string changes.
export default function ScrollToTop() {
  const { pathname, search } = useLocation()
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname, search])
  return null
}
