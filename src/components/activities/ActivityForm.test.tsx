import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ActivityForm, type ActivityFormValues } from './ActivityForm'

function renderForm(props: Partial<React.ComponentProps<typeof ActivityForm>> = {}) {
  const onSubmit = vi.fn()
  const onCancel = vi.fn()
  render(
    <ActivityForm mode="create" onSubmit={onSubmit} onCancel={onCancel} {...props} />,
  )
  return { onSubmit, onCancel }
}

const validValues: ActivityFormValues = {
  title: 'Set up registration desk',
  description: 'Lay out badges and signage before doors open.',
  category: 'event_support',
  priority: 'high',
}

describe('ActivityForm', () => {
  beforeEach(() => vi.clearAllMocks())

  it('blocks submission and lists errors when required fields are empty', async () => {
    const user = userEvent.setup()
    const { onSubmit } = renderForm()

    await user.click(screen.getByRole('button', { name: /create activity/i }))

    expect(await screen.findByText(/title is required/i)).toBeInTheDocument()
    expect(screen.getByText(/description is required/i)).toBeInTheDocument()
    expect(onSubmit).not.toHaveBeenCalled()
  })

  it('submits the entered values once valid', async () => {
    const user = userEvent.setup()
    const { onSubmit } = renderForm()

    await user.type(screen.getByLabelText(/^title$/i), validValues.title)
    await user.type(screen.getByLabelText(/^description$/i), validValues.description)
    await user.click(screen.getByRole('button', { name: /create activity/i }))

    await waitFor(() => expect(onSubmit).toHaveBeenCalledTimes(1))
    expect(onSubmit.mock.calls[0][0]).toMatchObject({
      title: validValues.title,
      description: validValues.description,
    })
  })

  it('pre-populates from initialValues in edit mode', () => {
    renderForm({ mode: 'edit', initialValues: validValues })

    expect(screen.getByLabelText(/^title$/i)).toHaveValue(validValues.title)
    expect(screen.getByLabelText(/^description$/i)).toHaveValue(validValues.description)
    expect(screen.getByRole('button', { name: /save changes/i })).toBeInTheDocument()
  })

  it('adopts initialValues that arrive after mount', async () => {
    // Edit mode fetches asynchronously; the form mounts empty and must take on
    // the record once it loads rather than staying on its defaults.
    const { rerender } = render(
      <ActivityForm mode="edit" onSubmit={vi.fn()} onCancel={vi.fn()} />,
    )
    expect(screen.getByLabelText(/^title$/i)).toHaveValue('')

    rerender(
      <ActivityForm
        mode="edit"
        initialValues={validValues}
        onSubmit={vi.fn()}
        onCancel={vi.fn()}
      />,
    )

    await waitFor(() =>
      expect(screen.getByLabelText(/^title$/i)).toHaveValue(validValues.title),
    )
  })

  it('disables submit while a request is in flight', () => {
    // Label-only feedback previously allowed a double submit, which would
    // create a duplicate activity or race two updates.
    renderForm({ isSubmitting: true })
    expect(screen.getByRole('button', { name: /creating/i })).toBeDisabled()
  })

  it('surfaces a backend error inline', () => {
    renderForm({
      error: { code: 'VALIDATION_ERROR', message: 'Title already used.', status: 422 },
    })
    expect(screen.getByText('Title already used.')).toBeInTheDocument()
  })

  it('calls onCancel without submitting', async () => {
    const user = userEvent.setup()
    const { onCancel, onSubmit } = renderForm()

    await user.click(screen.getByRole('button', { name: /cancel/i }))

    expect(onCancel).toHaveBeenCalledTimes(1)
    expect(onSubmit).not.toHaveBeenCalled()
  })

  it('rejects an over-long title', async () => {
    const user = userEvent.setup()
    const { onSubmit } = renderForm({
      initialValues: { ...validValues, title: 'x'.repeat(201) },
    })

    await user.click(screen.getByRole('button', { name: /create activity/i }))

    expect(await screen.findByText(/200 characters or less/i)).toBeInTheDocument()
    expect(onSubmit).not.toHaveBeenCalled()
  })
})
