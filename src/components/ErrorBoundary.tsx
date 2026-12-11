/**
 * ErrorBoundary — catches React render errors to prevent white-screen crashes.
 *
 * Displays a recoverable fallback and reports the failure through the
 * observability abstraction, so wiring a real monitoring vendor later needs no
 * change here.
 */

import React, { Component, type ReactNode } from 'react'
import { ErrorFallback } from './ErrorFallback'
import { logger } from '@/lib/logger'
import { errorReporter } from '@/lib/observability'

interface ErrorBoundaryProps {
  children: ReactNode
  fallback?: ReactNode
  onError?: (error: Error, errorInfo: React.ErrorInfo) => void
  /** Identifies which part of the tree failed, e.g. "route:/admin/reports". */
  boundaryName?: string
}

interface ErrorBoundaryState {
  hasError: boolean
  error: Error | null
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props)
    this.state = {
      hasError: false,
      error: null,
    }
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      error,
    }
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo): void {
    logger.error('ErrorBoundary caught an error', error)

    errorReporter.captureException(
      error,
      {
        boundary: this.props.boundaryName ?? 'root',
        componentStack: errorInfo.componentStack,
      },
      'fatal',
    )

    this.props.onError?.(error, errorInfo)
  }

  handleReset = (): void => {
    this.setState({
      hasError: false,
      error: null,
    })
  }

  render(): ReactNode {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback
      }

      return <ErrorFallback error={this.state.error} onReset={this.handleReset} />
    }

    return this.props.children
  }
}
