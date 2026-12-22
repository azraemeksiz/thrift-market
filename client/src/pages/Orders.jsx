import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { ListingImage } from '../components/ListingCard'
import { formatDate, formatPrice } from '../constants'
import { useRealtime } from '../realtime'

export default function Orders() {
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') === 'sales' ? 'sales' : 'purchases'
  const [orders, setOrders] = useState(null)
  const [error, setError] = useState('')
  const { subscribe } = useRealtime()

  const load = useCallback(() => {
    api(tab === 'sales' ? '/orders/sales' : '/orders/me')
      .then((data) => (setOrders(data), setError('')))
      .catch((err) => setError(err.message))
  }, [tab])

  useEffect(() => {
    setOrders(null)
    load()
  }, [load])

  // reload sales when something is sold
  useEffect(
    () => subscribe((e) => e.type === 'notification' && e.event === 'listing_sold' && tab === 'sales' && load()),
    [subscribe, load, tab],
  )

  return (
    <>
      <h1>Orders</h1>
      <div className="tabs">
        <button className={tab === 'purchases' ? 'active' : ''} onClick={() => setParams({})}>Purchases</button>
        <button className={tab === 'sales' ? 'active' : ''} onClick={() => setParams({ tab: 'sales' })}>Sales</button>
      </div>
      {error && <p className="error">{error}</p>}
      {orders?.length === 0 && <p className="empty">{tab === 'sales' ? 'Nothing sold yet.' : 'You have not bought anything yet.'}</p>}
      <div className="order-list">
        {orders?.map((o) => (
          <div key={o.id} className="order">
            <ListingImage listing={{ image_url: o.listing_image_url, title: o.listing_title }} className="thumb" />
            <div className="grow">
              <Link to={`/listings/${o.listing_id}`}><strong>{o.listing_title}</strong></Link>
              <div className="muted small">
                Size {o.listing_size} · {tab === 'sales' ? `bought by ${o.buyer_name}` : `sold by ${o.seller_name}`} · {formatDate(o.created_at)}
              </div>
            </div>
            <strong className="price">{formatPrice(o.price)}</strong>
            <Link
              className="btn btn-secondary"
              to={`/messages/${tab === 'sales' ? o.buyer_id : o.seller_id}?listing=${o.listing_id}`}
            >
              Message
            </Link>
          </div>
        ))}
      </div>
    </>
  )
}
