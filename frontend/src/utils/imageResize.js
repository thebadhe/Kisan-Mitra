const MAX_DIM = 1024
const MAX_BYTES = 4 * 1024 * 1024

export async function resizePlantPhoto(file) {
  if (!file || !file.type.startsWith('image/')) {
    throw new Error('invalid_image')
  }

  const bitmap = await createImageBitmap(file)
  const scale = Math.min(1, MAX_DIM / Math.max(bitmap.width, bitmap.height))
  const width = Math.max(1, Math.round(bitmap.width * scale))
  const height = Math.max(1, Math.round(bitmap.height * scale))

  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  ctx.drawImage(bitmap, 0, 0, width, height)
  bitmap.close?.()

  const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.8))
  if (!blob || blob.size > MAX_BYTES) {
    throw new Error('image_too_large')
  }

  return new File([blob], 'plant.jpg', { type: 'image/jpeg' })
}
