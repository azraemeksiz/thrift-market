// used for both /sell and /listings/:id/edit
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { CATEGORIES, CONDITIONS, SIZES } from '../constants'

const EMPTY = { title: '', description: '', category: 'tops', size: 'M', condition: 'good', price: '', image_url: '' }

export default function Sell() {
  const { id } = useParams()
  const editing = Boolean(id)
  const navigate = useNavigate()
  const [form, setForm] = useState(EMPTY)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!editing) return setForm(EMPTY)
    api(`/listings/${id}`)
      .then((l) => setForm({ ...l, price: String(l.price), image_url: l.image_url ?? '' }))
      .catch((err) => setError(err.message))
  }, [id, editing])

  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }))

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    const body = {
      title: form.title.trim(),
      description: form.description.trim(),
      category: form.category,
      size: form.size,
      condition: form.condition,
      price: Number(form.price),
      image_url: form.image_url.trim() || null,
    }
    try {
      const saved = editing
        ? await api(`/listings/${id}`, { method: 'PATCH', body })
        : await api('/listings', { method: 'POST', body })
      navigate(`/listings/${saved.id}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="form wide" onSubmit={submit}>
      <h1>{editing ? 'Edit listing' : 'Sell an item'}</h1>
      <label>
        Title
        <input value={form.title} onChange={set('title')} required minLength={3} maxLength={100} placeholder="e.g. Levi's 501 jeans" />
      </label>
      <label>
        Description
        <textarea value={form.description} onChange={set('description')} rows={4} maxLength={2000} placeholder="Colour, material, any flaws…" />
      </label>
      <div className="row">
        <label>
          Category
          <select value={form.category} onChange={set('category')}>
            {Object.entries(CATEGORIES).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        <label>
          Size
          <select value={form.size} onChange={set('size')}>
            {SIZES.map((s) => <option key={s}>{s}</option>)}
          </select>
        </label>
        <label>
          Condition
          <select value={form.condition} onChange={set('condition')}>
            {Object.entries(CONDITIONS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
      </div>
      <div className="row">
        <label>
          Price (€)
          <input type="number" min="0.01" step="0.01" value={form.price} onChange={set('price')} required />
        </label>
        <label className="grow">
          Image URL (optional)
          <input type="url" value={form.image_url} onChange={set('image_url')} placeholder="https://…" />
        </label>
      </div>
      {error && <p className="error">{error}</p>}
      <button className="btn btn-block" disabled={busy}>{editing ? 'Save changes' : 'Publish listing'}</button>
    </form>
  )
}
