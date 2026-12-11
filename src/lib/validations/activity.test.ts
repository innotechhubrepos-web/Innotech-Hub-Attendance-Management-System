import { describe, it, expect } from 'vitest'
import {
  createActivitySchema,
  updateActivitySchema,
  submitActivitySchema,
  approveSubmissionSchema,
  rejectSubmissionSchema,
} from './activity.ts'

describe('Activity Validation', () => {
  describe('Create Activity Validation', () => {
    it('should validate complete activity data', () => {
      const data = {
        event_id: 'evt1',
        title: 'Complete Survey',
        description: 'Fill out the volunteer feedback survey',
        instructions: 'Please provide detailed feedback',
        priority: 'medium',
        due_date: '2024-12-15T17:00:00Z',
        requires_submission: true,
        allowed_attachment_types: ['pdf', 'doc'],
        max_attachment_size_mb: 5,
      }
      expect(createActivitySchema.parse(data)).toBeDefined()
    })

    it('should require title', () => {
      const data = {
        event_id: 'evt1',
        title: '',
        description: 'Description',
        priority: 'medium',
        due_date: '2024-12-15T17:00:00Z',
        requires_submission: false,
      }
      expect(() => createActivitySchema.parse(data)).toThrow()
    })

    it('should require description', () => {
      const data = {
        event_id: 'evt1',
        title: 'Title',
        description: '',
        priority: 'medium',
        due_date: '2024-12-15T17:00:00Z',
        requires_submission: false,
      }
      expect(() => createActivitySchema.parse(data)).toThrow()
    })

    it('should require valid priority', () => {
      const data = {
        event_id: 'evt1',
        title: 'Title',
        description: 'Description',
        priority: 'critical',
        due_date: '2024-12-15T17:00:00Z',
        requires_submission: false,
      }
      expect(() => createActivitySchema.parse(data)).toThrow()
    })

    it('should enforce max title length', () => {
      const data = {
        event_id: 'evt1',
        title: 'a'.repeat(201),
        description: 'Description',
        priority: 'medium',
        due_date: '2024-12-15T17:00:00Z',
        requires_submission: false,
      }
      expect(() => createActivitySchema.parse(data)).toThrow()
    })

    it('should validate max attachment size', () => {
      const data = {
        event_id: 'evt1',
        title: 'Title',
        description: 'Description',
        priority: 'medium',
        due_date: '2024-12-15T17:00:00Z',
        requires_submission: false,
        max_attachment_size_mb: 150,
      }
      expect(() => createActivitySchema.parse(data)).toThrow()
    })

    it('should allow minimal activity without optional fields', () => {
      const data = {
        event_id: 'evt1',
        title: 'Title',
        description: 'Description',
        priority: 'low',
        due_date: '2024-12-15T17:00:00Z',
        requires_submission: false,
      }
      expect(createActivitySchema.parse(data)).toBeDefined()
    })
  })

  describe('Update Activity Validation', () => {
    it('should allow partial updates', () => {
      const data = {
        title: 'Updated Title',
        priority: 'high',
      }
      expect(updateActivitySchema.parse(data)).toBeDefined()
    })

    it('should allow empty object', () => {
      const data = {}
      expect(updateActivitySchema.parse(data)).toBeDefined()
    })

    it('should validate title when provided', () => {
      const data = {
        title: '',
      }
      expect(() => updateActivitySchema.parse(data)).toThrow()
    })

    it('should still validate priority when provided', () => {
      const data = {
        priority: 'invalid',
      }
      expect(() => updateActivitySchema.parse(data)).toThrow()
    })
  })

  describe('Submit Activity Validation', () => {
    it('should validate complete submission', () => {
      const data = {
        activity_id: 'act1',
        event_id: 'evt1',
        notes: 'Completed with notes',
        attachment_base64s: [
          {
            file_name: 'report.pdf',
            content: 'base64content',
            mime_type: 'application/pdf',
          },
        ],
      }
      expect(submitActivitySchema.parse(data)).toBeDefined()
    })

    it('should require activity_id', () => {
      const data = {
        activity_id: '',
        event_id: 'evt1',
      }
      expect(() => submitActivitySchema.parse(data)).toThrow()
    })

    it('should require event_id', () => {
      const data = {
        activity_id: 'act1',
        event_id: '',
      }
      expect(() => submitActivitySchema.parse(data)).toThrow()
    })

    it('should allow submission without attachments', () => {
      const data = {
        activity_id: 'act1',
        event_id: 'evt1',
      }
      expect(submitActivitySchema.parse(data)).toBeDefined()
    })
  })

  describe('Approve Submission Validation', () => {
    it('should validate approval', () => {
      const data = {
        submission_id: 'sub1',
        admin_remarks: 'Good work',
      }
      expect(approveSubmissionSchema.parse(data)).toBeDefined()
    })

    it('should require submission_id', () => {
      const data = {
        submission_id: '',
      }
      expect(() => approveSubmissionSchema.parse(data)).toThrow()
    })

    it('should allow approval without remarks', () => {
      const data = {
        submission_id: 'sub1',
      }
      expect(approveSubmissionSchema.parse(data)).toBeDefined()
    })
  })

  describe('Reject Submission Validation', () => {
    it('should validate rejection', () => {
      const data = {
        submission_id: 'sub1',
        feedback: 'Please provide more details',
        allow_resubmission: true,
        resubmission_deadline: '2024-12-20T17:00:00Z',
      }
      expect(rejectSubmissionSchema.parse(data)).toBeDefined()
    })

    it('should require feedback', () => {
      const data = {
        submission_id: 'sub1',
        feedback: '',
      }
      expect(() => rejectSubmissionSchema.parse(data)).toThrow()
    })

    it('should require submission_id', () => {
      const data = {
        submission_id: '',
        feedback: 'Feedback',
      }
      expect(() => rejectSubmissionSchema.parse(data)).toThrow()
    })
  })
})
