import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ExportDialog } from './ExportDialog'

vi.mock('@/services/reporting-service', () => ({
  reportingService: { export: vi.fn().mockResolvedValue(new Blob(['x'])) },
}))

function renderDialog(props: Partial<React.ComponentProps<typeof ExportDialog>> = {}) {
  const onClose = vi.fn()
  const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <ExportDialog onClose={onClose} {...props} />
    </QueryClientProvider>,
  )
  return { onClose }
}

describe('ExportDialog accessibility', () => {
  beforeEach(() => vi.clearAllMocks())

  it('exposes dialog semantics with a resolvable accessible name', () => {
    renderDialog()
    const dialog = screen.getByRole('dialog')
    expect(dialog).toHaveAttribute('aria-modal', 'true')
    // The name comes from aria-labelledby pointing at the title.
    expect(dialog).toHaveAccessibleName(/export attendance report/i)
  })

  it('closes on Escape', () => {
    const { onClose } = renderDialog()
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('closes when the backdrop is clicked but not the panel', () => {
    const { onClose } = renderDialog()

    // Clicking inside the panel must not dismiss.
    fireEvent.click(screen.getByRole('dialog'))
    expect(onClose).not.toHaveBeenCalled()

    // Clicking the backdrop (the dialog's parent) dismisses.
    const backdrop = screen.getByRole('dialog').parentElement as HTMLElement
    fireEvent.click(backdrop)
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('renders nothing when closed', () => {
    renderDialog({ open: false })
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })
})
