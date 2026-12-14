export type ChartRow = (string | number | boolean | null)[]

export type ChartPoint = { label: string; value: number }

export type ChartData = {
  points: ChartPoint[]
  valueName: string
  labelName: string
  total: number
}

export const MAX_POINTS = 30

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
  }
}
