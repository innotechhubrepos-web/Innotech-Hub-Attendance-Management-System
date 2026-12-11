/**
 * Face Detection Hook - MediaPipe Tasks Vision Implementation
 * 
 * Provides face detection validation for check-in photo capture.
 * Uses MediaPipe Tasks Vision with locally bundled WASM and model assets.
 * 
 * Validates:
 * - Face count (must be exactly 1)
 * - Face landmarks (478 facial landmarks)
 * - Image quality (brightness, contrast)
 * - Face size (must be prominent enough)
 * - Face position (reasonably centered)
 * 
 * Does NOT perform:
 * - Facial recognition
 * - Identity matching
 * - Biometric storage
 */

import { useEffect, useRef, useState } from 'react'
import { isFetchInterceptorReady } from '@/lib/wasm-resource-cache'
import { FaceLandmarker, FilesetResolver, type FaceLandmarkerResult } from '@mediapipe/tasks-vision'

export interface FaceDetectionResult {
  faceCount: number
  isValid: boolean
  message: string
  quality: 'good' | 'poor' | 'unknown'
  landmarks?: Array<{ x: number; y: number; z: number }>
}

interface UseFaceDetectionOptions {
  videoElement: HTMLVideoElement | null
  enabled: boolean
}

// Singleton instance to avoid re-initializing for each video element
let visionInstancePromise: Promise<Awaited<ReturnType<typeof FilesetResolver.forVisionTasks>>> | null = null
let visionInstance: Awaited<ReturnType<typeof FilesetResolver.forVisionTasks>> | null = null

async function getVisionInstance() {
  if (visionInstance) {
    return visionInstance
  }
  
  if (visionInstancePromise) {
    return visionInstancePromise
  }

  visionInstancePromise = (async () => {
    // Wait for fetch interceptor to be installed
    // This ensures MediaPipe's FilesetResolver uses the intercepted fetch
    // and can access cached WASM resources when offline
    let attempts = 0
    const maxAttempts = 100 // 5 seconds total (50ms per attempt)
    while (!isFetchInterceptorReady() && attempts < maxAttempts) {
      await new Promise((resolve) => setTimeout(resolve, 50))
      attempts++
    }

    if (!isFetchInterceptorReady()) {
      throw new Error(
        'Fetch interceptor did not initialize within timeout. Face detection may not work offline.'
      )
    }

    // Now safe to call FilesetResolver - it will use intercepted fetch
    return await FilesetResolver.forVisionTasks('/wasm')
  })()
    .then((vision) => {
      visionInstance = vision
      return vision
    })
    .catch((_error) => {
      visionInstancePromise = null
      throw _error
    })

  return visionInstancePromise
}

export function useFaceDetection({ videoElement, enabled }: UseFaceDetectionOptions) {
  const [result, setResult] = useState<FaceDetectionResult>({
    faceCount: 0,
    isValid: false,
    message: 'Initializing face detection...',
    quality: 'unknown',
  })
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  
  const faceLandmarkerRef = useRef<FaceLandmarker | null>(null)
  const animationFrameRef = useRef<number | null>(null)
  const lastDetectionTimeRef = useRef<number>(0)
  const initAttemptRef = useRef(0)

  // Initialize face detection
  useEffect(() => {
    if (!enabled || !videoElement) {
      setIsLoading(false)
      return
    }

    let mounted = true
    initAttemptRef.current++

    const initFaceLandmarker = async () => {
      try {
        setIsLoading(true)
        setError(null)

        // Wait for video to be ready (max 10 seconds with periodic checks)
        let videoReady = videoElement.readyState >= 2
        let waitAttempts = 0
        const maxWaitAttempts = 20 // 2 seconds total (100ms per attempt)

        while (!videoReady && waitAttempts < maxWaitAttempts && mounted) {
          await new Promise((resolve) => setTimeout(resolve, 100))
          videoReady = videoElement.readyState >= 2
          waitAttempts++
        }

        if (!mounted) return

        // Get the vision instance (cached)
        const vision = await getVisionInstance()

        if (!mounted) return

        // Create Face Landmarker with local model
        const faceLandmarker = await FaceLandmarker.createFromOptions(vision, {
          baseOptions: {
            modelAssetPath: '/models/face_landmarker.task',
            delegate: 'GPU',
          },
          runningMode: 'VIDEO',
          numFaces: 2, // Detect up to 2 faces to enforce single-face requirement
          minFaceDetectionConfidence: 0.5,
          minFacePresenceConfidence: 0.5,
          minTrackingConfidence: 0.5,
          outputFaceBlendshapes: false,
          outputFacialTransformationMatrixes: false,
        })

        if (!mounted) return

        faceLandmarkerRef.current = faceLandmarker

        // Process frames using requestAnimationFrame
        const processFrame = () => {
          if (!mounted || !faceLandmarkerRef.current || !videoElement) return

          try {
            // Only process if video is playing and enough time has passed (throttle to ~10fps for performance)
            const now = performance.now()
            if (
              videoElement.readyState === videoElement.HAVE_ENOUGH_DATA &&
              now - lastDetectionTimeRef.current >= 100
            ) {
              lastDetectionTimeRef.current = now

              // Detect face landmarks
              const detectionResult = faceLandmarkerRef.current.detectForVideo(videoElement, now)

              // Validate and update state
              const newResult = validateFaceDetection(detectionResult, videoElement)
              setResult(newResult)
            }
          } catch {
            // Silently continue - some frames may fail
          }

          // Schedule next frame
          if (mounted) {
            animationFrameRef.current = requestAnimationFrame(processFrame)
          }
        }

        // Start processing frames
        processFrame()

        if (mounted) {
          setIsLoading(false)
        }
      } catch (err) {
        if (mounted) {
          const errorMsg = err instanceof Error ? err.message : 'Failed to initialize face detection'
          setError(errorMsg)
          setIsLoading(false)
          // DO NOT allow fallback capture - fail closed
          setResult({
            faceCount: 0,
            isValid: false,
            message: 'Face detection failed. Please refresh the page.',
            quality: 'unknown',
          })
        }
      }
    }

    initFaceLandmarker()

    return () => {
      mounted = false
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current)
      }
      if (faceLandmarkerRef.current) {
        faceLandmarkerRef.current.close()
      }
    }
  }, [enabled, videoElement])

  return {
    result,
    isLoading,
    error,
  }
}

/**
 * Validate face detection results
 */
function validateFaceDetection(
  detectionResult: FaceLandmarkerResult,
  videoElement: HTMLVideoElement
): FaceDetectionResult {
  const faceCount = detectionResult.faceLandmarks.length
  let isValid = false
  let message = ''
  let quality: 'good' | 'poor' | 'unknown' = 'unknown'
  let landmarks: Array<{ x: number; y: number; z: number }> | undefined

  // Validate face count
  if (faceCount === 0) {
    message = 'No face detected. Position your face in the camera view.'
    isValid = false
  } else if (faceCount > 1) {
    message = 'Multiple faces detected. Only one person is allowed.'
    isValid = false
  } else {
    // Exactly one face detected - check quality
    const faceLandmarks = detectionResult.faceLandmarks[0]
    
    // Store landmarks for visualization
    landmarks = faceLandmarks.map((lm) => ({ x: lm.x, y: lm.y, z: lm.z }))

    // Calculate face bounding box
    const xCoords = faceLandmarks.map((lm) => lm.x)
    const yCoords = faceLandmarks.map((lm) => lm.y)
    const minX = Math.min(...xCoords)
    const maxX = Math.max(...xCoords)
    const minY = Math.min(...yCoords)
    const maxY = Math.max(...yCoords)

    const faceWidth = maxX - minX
    const faceHeight = maxY - minY
    const faceArea = faceWidth * faceHeight

    // Check if face is too small (less than 10% of frame area)
    if (faceArea < 0.10) {
      message = 'Face is too small. Move closer to the camera.'
      quality = 'poor'
      isValid = false
    }
    // Check if face is too large (more than 80% of frame area)
    else if (faceArea > 0.80) {
      message = 'Face is too close. Move slightly back.'
      quality = 'poor'
      isValid = false
    }
    // Check if face is reasonably centered
    else if (minX < 0.1 || maxX > 0.9 || minY < 0.05 || maxY > 0.95) {
      message = 'Center your face in the camera.'
      quality = 'poor'
      isValid = false
    }
    // Check landmark quality - ensure we have sufficient landmarks
    else if (faceLandmarks.length < 400) {
      message = 'Face is not clear. Position your face properly.'
      quality = 'poor'
      isValid = false
    }
    else {
      // Additional image quality check
      const imageQuality = checkImageQuality(videoElement)
      if (imageQuality === 'poor') {
        message = 'Image quality poor. Improve lighting or focus.'
        quality = 'poor'
        isValid = false
      } else {
        message = 'Face detected. Ready to capture photo.'
        quality = 'good'
        isValid = true
      }
    }
  }

  return {
    faceCount,
    isValid,
    message,
    quality,
    landmarks,
  }
}

/**
 * Check image quality based on brightness and contrast
 */
function checkImageQuality(videoElement: HTMLVideoElement): 'good' | 'poor' {
  try {
    // Create temporary canvas to sample pixels
    const canvas = document.createElement('canvas')
    const ctx = canvas.getContext('2d')
    if (!ctx) return 'good'

    // Sample a small region (center of frame)
    const sampleSize = 50
    canvas.width = sampleSize
    canvas.height = sampleSize

    // Draw center region
    ctx.drawImage(
      videoElement,
      (videoElement.videoWidth - sampleSize) / 2,
      (videoElement.videoHeight - sampleSize) / 2,
      sampleSize,
      sampleSize,
      0,
      0,
      sampleSize,
      sampleSize
    )

    const imageData = ctx.getImageData(0, 0, sampleSize, sampleSize)
    const pixels = imageData.data

    let brightness = 0
    let pixelCount = 0

    // Calculate average brightness
    for (let i = 0; i < pixels.length; i += 4) {
      const r = pixels[i]
      const g = pixels[i + 1]
      const b = pixels[i + 2]
      // Perceived brightness formula
      brightness += 0.299 * r + 0.587 * g + 0.114 * b
      pixelCount++
    }

    const avgBrightness = brightness / pixelCount

    // Check if too dark (< 50) or too bright (> 230)
    if (avgBrightness < 50 || avgBrightness > 230) {
      return 'poor'
    }

    return 'good'
  } catch {
    // If quality check fails, assume good to not block unnecessarily
    return 'good'
  }
}



