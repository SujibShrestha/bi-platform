import assert from 'node:assert/strict'
import { test } from 'node:test'

import { chartPoints, MAX_POINTS } from './chart-data.ts'

test('uses a text column as label and a numeric column as value', () => {
  const chart = chartPoints(
    ['customer', 'total'],
    [
      ['Sita', 1200],
      ['Ram', 100],
    ],
  )
  assert.deepEqual(chart?.points, [
    { label: 'Sita', value: 1200 },
    { label: 'Ram', value: 100 },
  ])
  assert.equal(chart?.labelName, 'customer')
  assert.equal(chart?.valueName, 'total')
})

test('falls back to the other numeric column when there is no text label', () => {
  const chart = chartPoints(
    ['year', 'sales'],
    [
      [2024, 10],
      [2025, 20],
    ],
  )
  assert.equal(chart?.valueName, 'sales')
  assert.deepEqual(chart?.points, [
    { label: '2024', value: 10 },
    { label: '2025', value: 20 },
  ])
})

test('labels rows when there is only one column', () => {
  const chart = chartPoints(['count'], [[5], [7]])
  assert.equal(chart?.labelName, 'Row')
  assert.deepEqual(chart?.points, [
    { label: '#1', value: 5 },
    { label: '#2', value: 7 },
  ])
})

test('returns null when there is nothing numeric to plot', () => {
  assert.equal(chartPoints(['name'], [['Ram'], ['Sita']]), null)
  assert.equal(chartPoints([], []), null)
})

test('picks a line chart for time-like labels', () => {
  assert.equal(
    chartPoints(
      ['month', 'sales'],
      [
        ['Jan', 10],
        ['Feb', 20],
      ],
    )?.autoType,
    'line',
  )
  assert.equal(
    chartPoints(
      ['year', 'sales'],
      [
        [2024, 10],
        [2025, 20],
      ],
    )?.autoType,
    'line',
  )
  assert.equal(
    chartPoints(
      ['created_at', 'amount'],
      [
        ['2025-01-01', 10],
        ['2025-02-01', 20],
      ],
    )?.autoType,
    'line',
  )
})

test('picks a bar chart for categories', () => {
  assert.equal(
    chartPoints(
      ['customer', 'total'],
      [
        ['Sita', 1200],
        ['Ram', 100],
      ],
    )?.autoType,
    'bar',
  )
  assert.equal(
    chartPoints(
      ['id', 'total'],
      [
        [1234, 1200],
        [5678, 100],
      ],
    )?.autoType,
    'bar',
  )
})

test('skips null values and caps points', () => {
  const rows: (string | number | null)[][] = Array.from(
    { length: MAX_POINTS + 5 },
    (_, index) => [`row ${index}`, index],
  )
  rows.splice(2, 1, ['missing', null])
  const chart = chartPoints(['name', 'value'], rows)
  assert.equal(chart?.points.length, MAX_POINTS)
  assert.equal(chart?.total, MAX_POINTS + 5)
  assert.ok(chart?.points.every((point) => typeof point.value === 'number'))
})
