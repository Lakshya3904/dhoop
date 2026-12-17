export type Seat = { id: string; x: number; y: number; accessible: boolean; walking_distance: number; available: boolean }
export type Obstacle = { id: string; name: string; x: number; y: number; width: number; depth: number; height: number }
export type Resident = { id: string; name: string; wheelchair: boolean; max_walking_distance: number | null; available_from: string; available_until: string; preferred_time: string | null }
export type Scenario = {
  id: string; name: string; synthetic: boolean; date: string; start_time: string; end_time: string; session_minutes: number
  location: { name: string; latitude: number; longitude: number; timezone: string }
  courtyard: { width: number; depth: number; obstacles: Obstacle[]; seats: Seat[] }
  residents: Resident[]
}
export type ScenarioSummary = { id: string; name: string; residents: number; seats: number; synthetic: boolean }
export type Frame = { minute: number; azimuth: number; elevation: number; daylight: boolean; shadows: [number, number][][]; sunlit_seats: string[] }
export type Session = { seat_id: string; start: number; end: number; sunlit_minutes: number; fully_sunlit: boolean }
export type Assignment = { resident_id: string; seat_id: string; start: number; end: number; sunlit_minutes: number; walking_distance: number; preference_deviation: number | null }
export type Schedule = { assignments: Assignment[]; unassigned: { resident_id: string; reason: string }[] }
export type Metrics = { residents_total: number; residents_assigned: number; residents_unassigned: number; coverage_percent: number; wheelchair_total: number; wheelchair_served: number; sunlight_minutes: number; preferred_total: number; preferred_assigned: number; exact_preferred_starts: number; preference_deviation_minutes: number; walking_distance_metres: number; unassigned_reasons: Record<string, number> }
export type Plan = { plan_id: string; version: number; effective_minute: number; scenario: Scenario; schedule: Schedule; metrics: Metrics }
export type InitialPlan = Plan & { frames: Frame[]; sessions: Session[]; baseline: { schedule: Schedule; metrics: Metrics } }
export type Repair = Plan & { changes: { resident_id: string; kind: string; before: Assignment | null; after: Assignment | null }[]; frozen_assignments: number; preserved_future_assignments: number }
export type Change = { kind: 'seat_availability'; seat_id: string; available: boolean } | { kind: 'late_arrival'; resident_id: string; available_from: string }

const base = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
async function request<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(`${base}/api${path}`, body === undefined ? undefined : {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
  })
  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    const detail = payload?.detail
    const message = Array.isArray(detail) ? detail.map((item: {loc?: string[]; msg: string}) => `${item.loc?.slice(1).join('.') || 'Input'}: ${item.msg}`).join('; ') : detail
    throw new Error(typeof message === 'string' ? message : `Request failed (${response.status})`)
  }
  return response.json()
}

export const listScenarios = () => request<ScenarioSummary[]>('/scenarios')
export const getScenario = (id: string) => request<Scenario>(`/scenarios/${encodeURIComponent(id)}`)
export const generatePlan = (scenario: Scenario) => request<InitialPlan>('/plans', scenario)
export const repairPlan = (plan: Plan, effective_minute: number, change: Change) => request<Repair>(`/plans/${encodeURIComponent(plan.plan_id)}/repair`, { expected_version: plan.version, effective_minute, change })
export const clock = (minute: number) => `${String(Math.floor(minute / 60)).padStart(2, '0')}:${String(minute % 60).padStart(2, '0')}`
export const timeMinute = (value: string) => Number(value.slice(0, 2)) * 60 + Number(value.slice(3, 5))
export const reasons: Record<string, string> = { no_available_sunlit_sessions: 'No open sunlit sessions', no_sunlit_session_within_availability: 'No sunlit session within availability', no_accessible_session: 'No suitable accessible seat', walking_distance_limit: 'Walking distance exceeds limit', capacity_competition: 'All feasible sessions allocated' }
