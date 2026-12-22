// same values as in the Listing Service
export const CATEGORIES = {
  tops: 'Tops',
  bottoms: 'Bottoms',
  dresses: 'Dresses',
  outerwear: 'Outerwear',
  shoes: 'Shoes',
  accessories: 'Accessories',
}

export const SIZES = ['XS', 'S', 'M', 'L', 'XL', 'XXL', 'One size']

export const CONDITIONS = {
  new: 'New with tags',
  like_new: 'Like new',
  good: 'Good',
  fair: 'Fair',
}

export const formatPrice = (price) => `€${Number(price).toFixed(2)}`

export const formatDate = (iso) =>
  new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })

export const formatTime = (iso) =>
  new Date(iso).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })
