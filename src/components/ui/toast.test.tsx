import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, act } from '@testing-library/react'
import { ToastProvider, useToast } from './toast'

/** Renders a button that fires a toast with the given options when clicked. */
function ToastTrigger(options: Parameters<ReturnType<typeof useToast>['toast']>[0]) {
  const { toast } = useToast()
  return <button onClick={() => toast(options)}>fire</button>
}

describe('ToastProvider persistence', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => {
    vi.runOnlyPendingTimers()
    vi.useRealTimers()
  })

  it('auto-dismisses a normal toast after its duration', () => {
    render(
      <ToastProvider>
        <ToastTrigger title="Routine" />
      </ToastProvider>,
    )

    act(() => screen.getByText('fire').click())
    expect(screen.getByText('Routine')).toBeInTheDocument()

    act(() => vi.advanceTimersByTime(5000))
    expect(screen.queryByText('Routine')).not.toBeInTheDocument()
  })

  it('keeps a persistent toast on screen past the default timeout', () => {
    render(
      <ToastProvider>
        <ToastTrigger title="Action required" persistent />
      </ToastProvider>,
    )

    act(() => screen.getByText('fire').click())
    expect(screen.getByText('Action required')).toBeInTheDocument()

    // Well past any auto-dismiss window.
    act(() => vi.advanceTimersByTime(60_000))
    expect(screen.getByText('Action required')).toBeInTheDocument()
  })

  it('lets the user dismiss a persistent toast manually', () => {
    render(
      <ToastProvider>
        <ToastTrigger title="Blocked" persistent />
      </ToastProvider>,
    )

    act(() => screen.getByText('fire').click())
    act(() => screen.getByLabelText('Dismiss notification').click())

    expect(screen.queryByText('Blocked')).not.toBeInTheDocument()
  })
})
