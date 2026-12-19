export type InputKey = 'rainfall_intensity' | 'cumulative_rain' | 'water_level'

export type TierCode = 'SAFE' | 'WATCH' | 'ALERT' | 'WARNING' | 'SEVERE'

export interface InputMeta {
  key: InputKey
  label: string
  unit: string
  description: string
  min: number
  max: number
  step: number
}

export interface OutputMeta {
  key: string
  label: string
  min: number
  max: number
  unit: string
}

export interface TierMeta {
  code: TierCode
  lower_bound: number
  upper_bound: number
  advisory: string
}

export interface ScenarioPreset extends InputValues {
  id: string
  name: string
  expected_tier: TierCode
}

export interface MetaResponse {
  title: string
  subtitle: string
  inference: string
  resolution: number
  rule_count: number
  inputs: InputMeta[]
  output: OutputMeta
  effective_score_range: { min: number; max: number }
  tiers: TierMeta[]
  scenarios: ScenarioPreset[]
  disclaimer: string
}

export interface InputValues {
  rainfall_intensity: number
  cumulative_rain: number
  water_level: number
}

export interface EvaluationResult {
  score: number
  tier: TierCode
  advisory: string
}

export interface ApiFieldIssue {
  field: string
  message: string
}

export interface MembershipCurveTerm {
  name: string
  kind: string
  params: number[]
  y: number[]
}

export interface MembershipVariable {
  key: string
  label: string
  unit: string
  role: 'input' | 'output'
  description: string
  range: [number, number]
  term_names: string[]
  x: number[]
  terms: MembershipCurveTerm[]
}

export interface MembershipsResponse {
  resolution: number
  plot_points: number
  variables: Record<string, MembershipVariable>
}

export interface RuleRecord {
  id: string
  label: string
  rainfall: string
  cumulative: string
  water: string
  risk: string
}

export interface RulesResponse {
  count: number
  rules: RuleRecord[]
}

export interface TermDegree {
  term: string
  degree: number
}

export interface FiringRule extends RuleRecord {
  firing_strength: number
}

export interface ActivationOutput {
  x: number[]
  aggregate: number[]
  terms: { term: string; y: number[] }[]
}

export interface ActivationResponse {
  inputs: InputValues
  memberships: Record<InputKey, TermDegree[]>
  rules: FiringRule[]
  output: ActivationOutput
  result: EvaluationResult
}

export interface SurfaceAxis {
  key: InputKey
  label: string
  unit: string
  role: string
  description: string
  values: number[]
}

export interface SurfaceFixed {
  key: InputKey
  label: string
  unit: string
  value: number
}

export interface SurfaceData {
  id: string
  title: string
  x: SurfaceAxis
  y: SurfaceAxis
  fixed: SurfaceFixed[]
  z: number[][]
}

export interface SurfaceResponse {
  generated_at: string
  points_per_axis: number
  resolution: number
  surfaces: SurfaceData[]
}

export interface BacktestEvent {
  id: string
  title: string
  location?: string
  kind?: string
  period_start?: string
  period_end?: string
  source?: string
  notes?: string
  [key: string]: unknown
}

export interface BacktestEventsResponse {
  events: BacktestEvent[]
}

export interface BacktestPoint extends InputValues {
  timestamp: string
  score: number
  tier: TierCode
}

export interface BacktestSummary {
  rows: number
  first_timestamp: string | null
  last_timestamp: string | null
  tier_counts: Record<TierCode, number>
  max_score: number | null
  max_score_timestamp: string | null
  max_tier: TierCode | null
}

export interface BacktestEventResponse {
  event: BacktestEvent
  points: BacktestPoint[]
  summary: BacktestSummary
}
