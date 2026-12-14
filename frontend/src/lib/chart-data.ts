export type ChartRow = (string | number | boolean | null)[]

export type ChartPoint = { label: string; value: number }

export type ChartData = {
  points: ChartPoint[]
  valueName: string
  labelName: string
  total: number
  autoType: 'bar' | 'line'
}

export const MAX_POINTS = 30

const TIME_NAME = /(^|_)(date|time|year|month|day|week|quarter|period)(_|$)|_at$/i
const TIME_VALUE =
  /^(\d{4}[-/]\d{1,2}([-/]\d{1,2})?([T ].*)?|(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*|\d{1,2}:\d{2})/i

// Time-like labels read better as a line; categories as bars.
function isTemporal(labelName: string, labels: string[]) {
  if (TIME_NAME.test(labelName)) return true
  if (labels.length === 0) return false
  const matches = labels.filter((label) => TIME_VALUE.test(label.trim())).length
  return matches / labels.length >= 0.8
}

// Picks the first numeric column as the series and a label column for the axis.
export function chartPoints(columns: string[], rows: ChartRow[]): ChartData | null {
  let valueIndex = columns.findIndex((_, index) =>
    rows.some((row) => typeof row[index] === 'number'),
  )
  if (valueIndex === -1) return null

  let labelIndex = columns.findIndex(
    (_, index) =>
      index !== valueIndex &&
      rows.some((row) => typeof row[index] === 'string' || typeof row[index] === 'boolean'),
  )
  if (labelIndex === -1 && columns.length > 1) {
    // All columns are numeric (e.g. year + sales): first column is the label.
    labelIndex = 0
    const laterNumeric = columns.findIndex(
      (_, index) => index > 0 && rows.some((row) => typeof row[index] === 'number'),
    )
    if (laterNumeric !== -1) valueIndex = laterNumeric
  }

  const points = rows
    .filter((row) => typeof row[valueIndex] === 'number')
    .slice(0, MAX_POINTS)
    .map((row, index) => ({
      label: labelIndex === -1 ? `#${index + 1}` : String(row[labelIndex] ?? '—'),
      value: row[valueIndex] as number,
    }))
  if (points.length === 0) return null

  return {
    points,
    valueName: columns[valueIndex],
    labelName: labelIndex === -1 ? 'Row' : columns[labelIndex],
    total: rows.length,
    autoType: isTemporal(
      labelIndex === -1 ? '' : columns[labelIndex],
      points.map((point) => point.label),
    )
      ? 'line'
      : 'bar',
  }
}
