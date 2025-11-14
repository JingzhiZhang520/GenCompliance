# Phase 5: E-Commerce Platform - Detailed Requirements

## Overview
Full-stack e-commerce platform with human-in-the-loop compliance review system.

## Core Philosophy
- **Safety First:** False positives encouraged over false negatives
- **Human-in-the-Loop:** AI assists, humans decide
- **Prevent Gaming:** Lock products during review, no seller overrides

## Product Status Flow

```
Seller Submits Product
        ↓
   AI Assessment
        ↓
    ┌───┴───┐
    ↓       ↓       ↓
APPROVED  FLAGGED  REJECTED
    ↓       ↓       ↓
Published PENDING  Blocked
          REVIEW
            ↓
      Admin Reviews
            ↓
        ┌───┴───┐
        ↓       ↓
    Approve  Reject
        ↓       ↓
    Published  Seller Fixes
                   ↓
              Resubmit
                   ↓
            (Full AI Check Again)
```

## MVP Features (Must Have)

### 1. Real-Time Compliance Check
- Immediate assessment when seller submits product
- Three states: APPROVED, PENDING_REVIEW, REJECTED
- APPROVED → Published immediately
- FLAGGED → Locked, goes to review queue
- REJECTED → Blocked, seller sees violations

### 2. Cost Optimization
- Store all assessments in database
- Never re-process same product
- Only assess NEW or MODIFIED products

### 3. Product Editing
- Sellers CAN edit APPROVED products
- Any edit triggers re-assessment
- Track edit history
- If flagged after edit → back to PENDING_REVIEW

### 4. Buyer Protection
- Buyers see ONLY APPROVED products
- PENDING_REVIEW and REJECTED hidden

### 5. Admin Compliance Dashboard
- Review queue for all PENDING_REVIEW products
- **Sorted by HIGH confidence first** (85%+ at top)
  - Rationale: High confidence = likely correct flag, easier to review
  - Human still reviews everything (AI assists, doesn't replace)
- Shows for each product:
  - All violations from all agents
  - Confidence scores
  - Regulatory citations
  - Product details

### 6. Admin Review Process
- Must review each product individually
- Provide detailed feedback when rejecting
- Specify exact requirements/documents needed
- Can bulk-approve ONLY after reviewing each one
- Sellers cannot override - only admins approve

### 7. Seller Resubmission
- Seller sees detailed rejection reasons
- Fixes product and resubmits
- Full AI check runs again
- If approved → published
- If flagged → back to review queue

### 8. Product Removal
- If seller doesn't respond → removed from listings
- Stays in database for tracking
- If relisted without changes → flagged again

### 9. In-App Notifications
- Sellers notified when flagged/rejected
- Admins notified when products enter queue

### 10. No Seller Blocking (Initially)
- Sellers NOT blocked for single violations
- Only blocked if pattern of gaming system
- Requires violation history tracking (Post-MVP)

## Post-MVP Features (Cherry on Top)

### Email Notifications
- Email sellers on status changes
- Email admins for high-priority reviews

### Seller Response Time Limits
- X days to respond after admin review
- Auto-escalation if no response

### Assessment History
- Full history of all assessments
- Track resubmissions
- Version control for changes

### Seller Violation Tracking
- Track patterns across products
- Block repeat offenders
- Compliance scores

### Advanced Analytics
- Trends dashboard
- Common violations
- Admin workload metrics

### Enhanced Dashboards
- Seller: product counts by status
- Seller: compliance score

## Technical Implementation Notes

### Database (Already Exists!)
- `Product` table has `compliance_status` field
- `ComplianceAssessment` table stores results
- `User` table has SELLER, ADMIN, REVIEWER roles
- `AuditLog` tracks all changes

### API Endpoints Needed
```
POST /api/v1/products              # Create product (triggers assessment)
PUT  /api/v1/products/{id}         # Edit product (triggers re-assessment)
GET  /api/v1/products/my-products  # Seller's products
GET  /api/v1/admin/review-queue    # Admin review queue
POST /api/v1/admin/approve/{id}    # Approve product
POST /api/v1/admin/reject/{id}     # Reject with feedback
```

### Key Considerations
1. **Performance:** Assessment takes ~20-30s, need loading UI
2. **Caching:** Check database before running AI
3. **Locking:** Prevent concurrent edits during assessment
4. **Notifications:** In-app only for MVP
5. **Sorting:** High confidence first in review queue

## Success Metrics
- False negative rate < 1% (no unsafe products published)
- False positive rate acceptable (safety first)
- Admin review time < 5 min per product
- Seller resubmission success rate > 70%
- System uptime > 99%

## Timeline Estimate
- Phase 4 (API): 1 week
- Phase 5 (Platform): 2 weeks
- **Total:** 3 weeks for full system
