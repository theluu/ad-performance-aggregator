const integer = new Intl.NumberFormat('en-US')

export const formatInteger = (value: string | number): string => integer.format(Number(value))

export const formatBytes = (bytes: number): string => {
  if (bytes >= 1024 ** 3) return `${(bytes / 1024 ** 3).toFixed(2)} GB`
  if (bytes >= 1024 ** 2) return `${(bytes / 1024 ** 2).toFixed(1)} MB`
  return `${Math.max(1, Math.round(bytes / 1024))} KB`
}

export const formatSeconds = (seconds: number | null): string =>
  seconds === null ? '-' : `${seconds.toFixed(2)} s`

export const formatTimestamp = (iso: string): string => new Date(iso).toLocaleString()

export const formatMoney = (value: string): string => {
  const [whole, fraction] = value.split('.')
  return `${integer.format(Number(whole))}${fraction ? `.${fraction}` : ''}`
}
