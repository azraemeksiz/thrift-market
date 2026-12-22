import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import ListingCard from '../components/ListingCard'

export default function MyListings() {
  const { user } = useAuth()
  const [listings, setListings] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api(`/listings?status=all&seller_id=${user.id}`).then(setListings).catch((err) => setError(err.message))
  }, [user.id])

  return (
    <>
      <div className="page-head">
        <h1>My listings</h1>
        <Link className="btn" to="/sell">+ New listing</Link>
      </div>
      {error && <p className="error">{error}</p>}
      {listings?.length === 0 && <p className="empty">You haven't listed anything yet.</p>}
      <div className="grid">
        {listings?.map((l) => <ListingCard key={l.id} listing={l} />)}
      </div>
    </>
  )
}
