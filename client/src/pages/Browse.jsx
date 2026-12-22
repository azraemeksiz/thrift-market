import { useEffect, useState } from 'react'
import { api } from '../api'
import ListingCard from '../components/ListingCard'
import { CATEGORIES, SIZES } from '../constants'

const SORTS = {
  newest: (a, b) => b.id - a.id,
  price_asc: (a, b) => a.price - b.price,
  price_desc: (a, b) => b.price - a.price,
}

export default function Browse() {
  const [filters, setFilters] = useState({ q: '', category: '', size: '' })
  const [sort, setSort] = useState('newest')
  const [listings, setListings] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    const params = new URLSearchParams()
    Object.entries(filters).forEach(([key, value]) => value && params.set(key, value))
    // wait a bit so we don't send a request on every key press
    const timer = setTimeout(() => {
      setLoading(true)
      api(`/listings?${params}`)
        .then((data) => !ignore && (setListings(data), setError('')))
        .catch((err) => !ignore && setError(err.message))
        .finally(() => !ignore && setLoading(false))
    }, 250)
    return () => {
      ignore = true
      clearTimeout(timer)
    }
  }, [filters])

  const set = (key, value) => setFilters((f) => ({ ...f, [key]: value }))
  const sorted = [...listings].sort(SORTS[sort])

  return (
    <>
      <h1>{filters.category ? CATEGORIES[filters.category] : 'All items'}</h1>

      <div className="categories">
        <button className={filters.category === '' ? 'active' : ''} onClick={() => set('category', '')}>All</button>
        {Object.entries(CATEGORIES).map(([value, label]) => (
          <button key={value} className={filters.category === value ? 'active' : ''} onClick={() => set('category', value)}>
            {label}
          </button>
        ))}
      </div>

      <div className="toolbar">
        <input placeholder="Search items" value={filters.q} onChange={(e) => set('q', e.target.value)} />
        <select value={filters.size} onChange={(e) => set('size', e.target.value)}>
          <option value="">Any size</option>
          {SIZES.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="newest">Newest first</option>
          <option value="price_asc">Price: low to high</option>
          <option value="price_desc">Price: high to low</option>
        </select>
        {!loading && <span className="result-count">{listings.length} items</span>}
      </div>

      {error && <p className="error">{error}</p>}
      {!loading && !error && listings.length === 0 && <p className="empty">No items match your search.</p>}
      <div className="grid">
        {sorted.map((l) => <ListingCard key={l.id} listing={l} />)}
      </div>
    </>
  )
}
