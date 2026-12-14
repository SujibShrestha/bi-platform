import { useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  XAxis,
  YAxis,
} from 'recharts'

import { Button } from '@/components/ui/button'
import {
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
  type ChartConfig,
} from '@/components/ui/chart'
import { chartPoints, MAX_POINTS, type ChartRow } from '@/lib/chart-data'

const COLORS = ['var(--chart-1)', 'var(--chart-2)', 'var(--chart-3)', 'var(--chart-4)', 'var(--chart-5)']
const CHART_TYPES = ['bar', 'line', 'pie'] as const

type ChartType = (typeof CHART_TYPES)[number]

function shortLabel(value: string) {
  return value.length > 14 ? `${value.slice(0, 13)}…` : value
}

export function ResultChart({ columns, rows }: { columns: string[]; rows: ChartRow[] }) {
  const chart = chartPoints(columns, rows)
  const [type, setType] = useState<ChartType>(chart?.autoType ?? 'bar')
  if (!chart) return null

  const config = {
    value: { label: chart.valueName, color: 'var(--chart-1)' },
  } satisfies ChartConfig

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-2">
        <p className="text-xs text-muted-foreground">
          {chart.valueName} by {chart.labelName}
          {chart.total > MAX_POINTS && ` · first ${MAX_POINTS} of ${chart.total} rows`}
        </p>
        <div role="group" aria-label="Chart type" className="flex gap-1">
          {CHART_TYPES.map((option) => (
            <Button
              key={option}
              type="button"
              size="sm"
              variant={type === option ? 'default' : 'outline'}
              aria-pressed={type === option}
              onClick={() => setType(option)}
              className="capitalize"
            >
              {option}
            </Button>
          ))}
        </div>
      </div>

      <ChartContainer config={config} className="h-[280px] w-full">
        {type === 'bar' ? (
          <BarChart accessibilityLayer data={chart.points}>
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis
              dataKey="label"
              tickLine={false}
              axisLine={false}
              interval="preserveStartEnd"
              tickFormatter={shortLabel}
            />
            <YAxis tickLine={false} axisLine={false} width={52} />
            <ChartTooltip content={<ChartTooltipContent />} />
            <Bar dataKey="value" fill="var(--color-value)" radius={[4, 4, 0, 0]}>
              {chart.points.map((_, index) => (
                <Cell key={index} fill={COLORS[index % COLORS.length]} />
              ))}
            </Bar>
          </BarChart>
        ) : type === 'line' ? (
          <LineChart accessibilityLayer data={chart.points}>
            <CartesianGrid vertical={false} strokeDasharray="3 3" />
            <XAxis
              dataKey="label"
              tickLine={false}
              axisLine={false}
              interval="preserveStartEnd"
              tickFormatter={shortLabel}
            />
            <YAxis tickLine={false} axisLine={false} width={52} />
            <ChartTooltip content={<ChartTooltipContent />} />
            <Line
              type="monotone"
              dataKey="value"
              stroke="var(--color-value)"
              strokeWidth={2}
              dot={false}
            />
          </LineChart>
        ) : (
          <PieChart accessibilityLayer>
            <ChartTooltip content={<ChartTooltipContent nameKey="label" />} />
            <Pie data={chart.points} dataKey="value" nameKey="label" strokeWidth={2} />
            {chart.points.map((_, index) => (
              <Cell key={index} fill={COLORS[index % COLORS.length]} />
            ))}
          </PieChart>
        )}
      </ChartContainer>
    </div>
  )
}
