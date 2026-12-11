import { useState, useRef, useCallback } from 'react'

export interface CameraState {
  photo: string | null // base64 encoded photo
  error: string | null
  loading: boolean
  hasCamera: boolean
}

/**
 * Custom hook for capturing photos from device camera.
 * Handles permission requests, canvas capture, and provides base64 encoded image.
 */
export function useCamera() {
  const [state, setState] = useState<CameraState>({
    photo: null,
    error: null,
    loading: false,
    hasCamera: !!navigator.mediaDevices,
  })

  const videoRef = useRef<HTMLVideoElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const streamRef = useRef<MediaStream | null>(null)

  // Request camera permission and start stream
  const startCamera = useCallback(async (): Promise<boolean> => {
    setState((prev) => ({ ...prev, loading: true, error: null }))

    if (!navigator.mediaDevices) {
      setState({
        photo: null,
        error: 'Camera access is not supported by your browser.',
        loading: false,
        hasCamera: false,
      })
      return false
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user' },
      })

      if (videoRef.current) {
        videoRef.current.srcObject = stream
        streamRef.current = stream
      }

      setState((prev) => ({ ...prev, loading: false, hasCamera: true }))
      return true
    } catch (err: unknown) {
      let errorMessage = 'Unable to access camera.'

      if (err instanceof DOMException) {
        if (err.name === 'NotAllowedError') {
          errorMessage = 'Camera permission denied. Please enable camera access in your settings.'
        } else if (err.name === 'NotFoundError') {
          errorMessage = 'No camera found on this device.'
        }
      }

      setState({
        photo: null,
        error: errorMessage,
        loading: false,
        hasCamera: false,
      })
      return false
    }
  }, [])

  // Stop camera stream
  const stopCamera = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop())
      streamRef.current = null
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null
    }
  }, [])

  // Capture photo from video stream
  const capturePhoto = useCallback((): string | null => {
    if (!videoRef.current || !canvasRef.current) {
      setState((prev) => ({
        ...prev,
        error: 'Video element not available.',
      }))
      return null
    }

    try {
      const context = canvasRef.current.getContext('2d')
      if (!context) {
        setState((prev) => ({
          ...prev,
          error: 'Unable to get canvas context.',
        }))
        return null
      }

      // Set canvas dimensions to match video
      canvasRef.current.width = videoRef.current.videoWidth
      canvasRef.current.height = videoRef.current.videoHeight

      // Draw video frame to canvas
      context.drawImage(videoRef.current, 0, 0)

      // Convert to base64
      const photoData = canvasRef.current.toDataURL('image/jpeg', 0.8)

      setState((prev) => ({ ...prev, photo: photoData, error: null }))
      return photoData
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to capture photo.'
      setState((prev) => ({
        ...prev,
        error: errorMessage,
      }))
      return null
    }
  }, [])

  // Retry capture (clear photo)
  const retryCapture = useCallback(() => {
    setState((prev) => ({ ...prev, photo: null, error: null }))
  }, [])

  return {
    ...state,
    videoRef,
    canvasRef,
    startCamera,
    stopCamera,
    capturePhoto,
    retryCapture,
  }
}
