import { useEffect } from 'react'
import { AlertCircle, Camera, RotateCcw, CheckCircle, UserX, Users } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { useCamera } from '@/hooks/use-camera'
import { useFaceDetection } from '@/hooks/use-face-detection'

interface CameraCaptureProps {
  onPhotoCapture?: (photoBase64: string) => void
  optional?: boolean
  disabled?: boolean
  isLoading?: boolean
  enableFaceDetection?: boolean
}

/**
 * Component for capturing photo evidence from device camera.
 * Requests permission, provides preview, and allows retry.
 * 
 * When enableFaceDetection is true, validates photo before capture:
 * - Exactly one face must be detected
 * - Image quality must be acceptable (lighting, focus)
 * - Face must be appropriately sized
 */
export function CameraCapture({
  onPhotoCapture,
  optional = false,
  disabled = false,
  isLoading = false,
  enableFaceDetection = false,
}: CameraCaptureProps) {
  const camera = useCamera()

  // Face detection for check-in validation
  const faceDetection = useFaceDetection({
    videoElement: camera.videoRef.current,
    enabled: enableFaceDetection && camera.hasCamera && !camera.photo,
  })

  useEffect(() => {
    // Start camera on mount
    if (!camera.photo && !camera.error) {
      camera.startCamera()
    }

    return () => {
      // Stop camera on unmount
      camera.stopCamera()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function handleCapture() {
    // If face detection is enabled, validate before capture
    if (enableFaceDetection && !faceDetection.result.isValid) {
      return
    }

    const photo = camera.capturePhoto()
    if (photo && onPhotoCapture) {
      onPhotoCapture(photo)
    }
  }

  // Determine validation icon
  const getValidationIcon = () => {
    if (!enableFaceDetection || faceDetection.isLoading) return null
    
    const { faceCount, isValid, quality } = faceDetection.result
    
    if (faceCount === 0) {
      return <UserX className="h-4 w-4 text-yellow-600" aria-hidden="true" />
    } else if (faceCount > 1) {
      return <Users className="h-4 w-4 text-red-600" aria-hidden="true" />
    } else if (isValid && quality === 'good') {
      return <CheckCircle className="h-4 w-4 text-green-600" aria-hidden="true" />
    } else if (quality === 'poor') {
      return <AlertCircle className="h-4 w-4 text-yellow-600" aria-hidden="true" />
    }
    
    return null
  }

  // Determine if capture button should be enabled
  // Face detection MUST work - no fallback bypass
  const canCapture = enableFaceDetection 
    ? (faceDetection.result.isValid && !faceDetection.isLoading && !faceDetection.error)
    : true

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Camera className="h-5 w-5" />
          Photo Evidence {optional && <span className="text-xs text-muted-foreground ml-auto">(Optional)</span>}
        </CardTitle>
        <CardDescription>Take a photo as evidence for your attendance</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {camera.error && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{camera.error}</AlertDescription>
          </Alert>
        )}

        {enableFaceDetection && faceDetection.error && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription className="flex items-center justify-between">
              <span>Face detection unavailable: {faceDetection.error}</span>
            </AlertDescription>
          </Alert>
        )}

        {/* Face detection validation feedback */}
        {enableFaceDetection && !camera.photo && camera.hasCamera && (
          <>
            {faceDetection.isLoading && (
              <Alert>
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>
                  Initializing face detection...
                </AlertDescription>
              </Alert>
            )}
            {!faceDetection.isLoading && (
              <Alert 
                variant={faceDetection.result.isValid ? 'default' : 'destructive'}
                className={faceDetection.result.isValid ? 'border-green-200 bg-green-50' : ''}
              >
                {getValidationIcon()}
                <AlertDescription className={faceDetection.result.isValid ? 'text-green-800' : ''}>
                  {faceDetection.result.message}
                </AlertDescription>
              </Alert>
            )}
          </>
        )}

        {camera.photo ? (
          <div className="space-y-3">
            <div className="rounded-lg overflow-hidden bg-muted">
              <img src={camera.photo} alt="Captured photo" className="w-full h-auto" />
            </div>
            <div className="flex gap-2">
              <Button
                variant="outline"
                onClick={camera.retryCapture}
                disabled={disabled || isLoading}
                className="flex-1"
              >
                <RotateCcw className="h-4 w-4 mr-2" />
                Retake Photo
              </Button>
              {onPhotoCapture && (
                <Button
                  onClick={handleCapture}
                  disabled={disabled || isLoading}
                  className="flex-1"
                  loading={isLoading}
                >
                  <Camera className="h-4 w-4 mr-2" />
                  Use This Photo
                </Button>
              )}
            </div>
          </div>
        ) : camera.hasCamera ? (
          <div className="space-y-3">
            <div className="relative bg-black rounded-lg overflow-hidden aspect-video">
              <video
                ref={camera.videoRef}
                autoPlay
                playsInline
                className="w-full h-full object-cover"
              />
              {/* Facial landmark overlay */}
              {enableFaceDetection && faceDetection.result.landmarks && faceDetection.result.isValid && (
                <canvas
                  ref={(canvas) => {
                    if (canvas && camera.videoRef.current && faceDetection.result.landmarks) {
                      const video = camera.videoRef.current
                      canvas.width = video.videoWidth || canvas.offsetWidth
                      canvas.height = video.videoHeight || canvas.offsetHeight
                      const ctx = canvas.getContext('2d')
                      if (ctx) {
                        ctx.clearRect(0, 0, canvas.width, canvas.height)
                        // Draw facial landmarks
                        ctx.fillStyle = '#00ff00'
                        faceDetection.result.landmarks.forEach((lm) => {
                          const x = lm.x * canvas.width
                          const y = lm.y * canvas.height
                          ctx.beginPath()
                          ctx.arc(x, y, 1, 0, 2 * Math.PI)
                          ctx.fill()
                        })
                        // Draw face mesh connections (simplified - key landmarks only)
                        ctx.strokeStyle = '#00ff0080'
                        ctx.lineWidth = 1
                        // Draw face oval
                        const faceOval = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
                        ctx.beginPath()
                        faceOval.forEach((idx, i) => {
                          if (idx < faceDetection.result.landmarks!.length) {
                            const lm = faceDetection.result.landmarks![idx]
                            const x = lm.x * canvas.width
                            const y = lm.y * canvas.height
                            if (i === 0) ctx.moveTo(x, y)
                            else ctx.lineTo(x, y)
                          }
                        })
                        ctx.closePath()
                        ctx.stroke()
                      }
                    }
                  }}
                  className="absolute inset-0 w-full h-full pointer-events-none"
                />
              )}
            </div>
            <Button
              onClick={handleCapture}
              disabled={disabled || isLoading || !canCapture}
              className="w-full"
              loading={camera.loading}
            >
              <Camera className="h-4 w-4 mr-2" />
              Take Photo
            </Button>
            {optional && (
              <p className="text-xs text-muted-foreground text-center">
                You can skip this and continue without a photo
              </p>
            )}
          </div>
        ) : (
          <Alert>
            <Camera className="h-4 w-4" />
            <AlertDescription>Camera is not available on this device.</AlertDescription>
          </Alert>
        )}

        {/* Hidden canvas for photo capture */}
        <canvas ref={camera.canvasRef} className="hidden" />
      </CardContent>
    </Card>
  )
}
