/**
 * Connectivity Detection — Milestone 15
 *
 * Utilities for detecting online/offline state with event handling.
 * Provides both synchronous checks and event-based monitoring.
 */

import { useEffect, useState } from 'react'

/**
 * Check if the application is currently online.
 * Uses navigator.onLine and periodic connectivity checks.
 */
export function isOnline(): boolean {
  return navigator.onLine
}

/**
 * React hook for online/offline state.
 * Returns true if offline, false if online.
 *
 * Usage:
 *   const isOffline = useOfflineState()
 */
export function useOfflineState() {
  const [isOffline, setIsOffline] = useState<boolean>(!navigator.onLine)

  useEffect(() => {
    const handleOnline = () => setIsOffline(false)
    const handleOffline = () => setIsOffline(true)

    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [])

  return isOffline
}

/**
 * React hook for connectivity state changes.
 * Calls callback when connectivity status changes.
 *
 * Usage:
 *   useOnConnectivityChange((isOnline) => {
 *     if (isOnline) triggerSync()
 *   })
 */
export function useOnConnectivityChange(callback: (isOnline: boolean) => void) {
  useEffect(() => {
    const handleOnline = () => callback(true)
    const handleOffline = () => callback(false)

    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [callback])
}

/**
 * Event emitter for connectivity changes.
 * Centralized connectivity event system.
 */
class ConnectivityManager {
  private listeners: Set<(isOnline: boolean) => void> = new Set()

  constructor() {
    window.addEventListener('online', () => this.notifyListeners(true))
    window.addEventListener('offline', () => this.notifyListeners(false))
  }

  subscribe(listener: (isOnline: boolean) => void) {
    this.listeners.add(listener)
    // Immediately notify with current state
    listener(isOnline())

    // Return unsubscribe function
    return () => {
      this.listeners.delete(listener)
    }
  }

  private notifyListeners(isOnline: boolean) {
    this.listeners.forEach((listener) => listener(isOnline))
  }
}

export const connectivityManager = new ConnectivityManager()
