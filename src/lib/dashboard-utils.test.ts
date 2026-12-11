import { describe, it, expect } from 'vitest'
import { summariseEventsReport } from './dashboard-utils'
import type { EventReportItem } from '@/types/reporting'

function row(over: Partial<EventReportItem> & { event_id: string }): EventReportItem {
  return {
    event_name: 'Event',
    registered_volunteers: 0,
    checked_in: 0,
    checked_out: 0,
    presence_rate: 0,
    activities_completed: 0,
    ...over,
  }
}

describe('summariseEventsReport', () => {
  it('sums registrations, check-ins and check-outs', () => {
    const result = summariseEventsReport([
      row({ event_id: 'a', registered_volunteers: 20, checked_in: 18, checked_out: 15 }),
      row({ event_id: 'b', registered_volunteers: 10, checked_in: 6, checked_out: 6 }),
    ])
    expect(result.eventCount).toBe(2)
    expect(result.totalRegistered).toBe(30)
    expect(result.totalCheckedIn).toBe(24)
    expect(result.totalCheckedOut).toBe(21)
  })

  it('computes the rate from summed totals, not an average of rates', () => {
    // A naive mean of per-event rates would give (0.9 + 0.5)/2 = 0.70 and weight
    // a tiny session equally; the true rate is 96/110 ≈ 0.87.
    const result = summariseEventsReport([
      row({ event_id: 'big', registered_volunteers: 100, checked_in: 90 }),
      row({ event_id: 'small', registered_volunteers: 10, checked_in: 6 }),
    ])
    expect(result.overallCheckInRate).toBeCloseTo(96 / 110, 5)
  })

  it('returns a zero rate rather than dividing by zero', () => {
    const result = summariseEventsReport([row({ event_id: 'a', registered_volunteers: 0 })])
    expect(result.overallCheckInRate).toBe(0)
  })

  it('handles an empty report', () => {
    expect(summariseEventsReport([])).toEqual({
      eventCount: 0,
      totalRegistered: 0,
      totalCheckedIn: 0,
      totalCheckedOut: 0,
      overallCheckInRate: 0,
    })
  })
})
