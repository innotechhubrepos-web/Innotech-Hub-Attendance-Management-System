import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Navigate, useLocation } from 'react-router-dom'
import { AlertCircle } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { useAuth } from '@/hooks/use-auth'
import { useLogin } from '@/hooks/use-login'
import { getAuthErrorMessage } from '@/lib/error-messages'
import { loginSchema, type LoginFormValues } from '@/lib/validations/auth'

/**
 * Sign-in screen. Validates locally (Zod), submits via the login mutation, and
 * surfaces backend failures inline. On success the AuthContext flips to
 * authenticated and the redirect below sends the user to their destination.
 */
export function LoginPage() {
  const { isAuthenticated, user, login, sessionExpired } = useAuth()
  const location = useLocation()
  const loginMutation = useLogin()

  const form = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '' },
  })

  // Where the user was headed before being bounced to /login (if anywhere).
  const from = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname

  // Already signed in → go to the intended page (within the user's area) or dashboard.
  if (isAuthenticated && user) {
    const dashboard = user.role === 'admin' ? '/admin' : '/member'
    const target = from && from.startsWith(dashboard) ? from : dashboard
    return <Navigate to={target} replace />
  }

  function onSubmit(values: LoginFormValues) {
    loginMutation.mutate(values, {
      onSuccess: (response) => login(response),
    })
  }

  const errorMessage = loginMutation.isError ? getAuthErrorMessage(loginMutation.error) : null

  return (
    <Card className="shadow-lg">
      <CardHeader className="space-y-1">
        <CardTitle className="text-2xl">Welcome back</CardTitle>
        <CardDescription>Sign in to continue to your dashboard.</CardDescription>
      </CardHeader>
      <CardContent>
        {sessionExpired && !errorMessage && (
          <Alert variant="warning" className="mb-4">
            <AlertCircle className="h-4 w-4" aria-hidden="true" />
            <AlertDescription>Your session expired. Please sign in again.</AlertDescription>
          </Alert>
        )}

        {errorMessage && (
          <Alert variant="destructive" className="mb-4">
            <AlertCircle className="h-4 w-4" aria-hidden="true" />
            <AlertDescription>{errorMessage}</AlertDescription>
          </Alert>
        )}

        <Form {...form}>
          <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)} noValidate>
            <FormField
              control={form.control}
              name="email"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Email</FormLabel>
                  <FormControl>
                    <Input
                      type="email"
                      placeholder="you@innotech-hub.com"
                      autoComplete="email"
                      disabled={loginMutation.isPending}
                      {...field}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="password"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Password</FormLabel>
                  <FormControl>
                    <Input
                      type="password"
                      placeholder="••••••••"
                      autoComplete="current-password"
                      disabled={loginMutation.isPending}
                      {...field}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <Button type="submit" className="w-full" loading={loginMutation.isPending}>
              {loginMutation.isPending ? 'Signing in…' : 'Sign in'}
            </Button>
          </form>
        </Form>
      </CardContent>
    </Card>
  )
}
