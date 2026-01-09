# Streaming Implementation - Deployment Checklist

## Pre-Deployment Validation

### Code Review
- [ ] Review `migration/services/dropbox_service.py` for streaming download
- [ ] Review `migration/services/sharepoint_service.py` for streaming upload
- [ ] Review `migration/tasks.py` for streaming pipeline
- [ ] Verify backward compatibility (old methods unchanged)
- [ ] Check error handling in all streaming methods
- [ ] Verify logging statements are present

### Configuration Review
- [ ] Verify `settings.py` has `Q_TIMEOUT: 3600`
- [ ] Verify `docker-compose.yml` has worker memory limits
- [ ] Check environment variables are documented
- [ ] Verify defaults work for all environments

### Documentation Review
- [ ] Read `STREAMING_ARCHITECTURE.md` for completeness
- [ ] Read `STREAMING_TESTING_GUIDE.md` for clarity
- [ ] Read `STREAMING_QUICK_REFERENCE.md` for accuracy
- [ ] Verify all code examples are correct

---

## Test Execution Checklist

### Unit Tests

#### Test 1: Streaming Download
- [ ] Run: `pytest migration/tests/test_streaming_download.py -v`
- [ ] Expected: 2 tests pass
  - [ ] test_download_file_stream_yields_chunks
  - [ ] test_download_file_stream_large_file
- [ ] Status: ✅ PASS / ❌ FAIL

#### Test 2: Streaming Upload  
- [ ] Run: `pytest migration/tests/test_streaming_upload.py -v`
- [ ] Expected: 2 tests pass
  - [ ] test_upload_file_stream_large_file
  - [ ] test_upload_file_stream_buffer_alignment
- [ ] Status: ✅ PASS / ❌ FAIL

#### Test 3: Integration Pipeline
- [ ] Run: `python manage.py test migration.tests.test_streaming_pipeline -v 2`
- [ ] Expected: 1 test pass
  - [ ] test_streaming_pipeline
- [ ] Status: ✅ PASS / ❌ FAIL

### Docker Integration Tests

#### Test 4: Docker Build
- [ ] Build: `docker-compose build`
- [ ] Expected: Build succeeds without errors
- [ ] Status: ✅ PASS / ❌ FAIL
- [ ] Notes: _________________

#### Test 5: Docker Start
- [ ] Run: `docker-compose up -d`
- [ ] Wait: 30 seconds for health checks
- [ ] Check: `docker ps` shows both services running
- [ ] Expected: Both web and worker healthy
- [ ] Status: ✅ PASS / ❌ FAIL
- [ ] Notes: _________________

#### Test 6: 100MB File Test
- [ ] Create test file: `dd if=/dev/zero of=/tmp/test_100mb.bin bs=1M count=100`
- [ ] Upload to Dropbox
- [ ] Create migration task via Django admin
- [ ] Monitor: `docker stats django-migrator-worker`
- [ ] Expected results:
  - [ ] Task completes within 5 minutes
  - [ ] Memory stays under 150MB
  - [ ] Status: completed
  - [ ] Error field: empty
- [ ] Status: ✅ PASS / ❌ FAIL
- [ ] Transfer time: _____ minutes
- [ ] Peak memory: _____ MB

#### Test 7: 1GB File Test (Main Test)
- [ ] Create test file: `dd if=/dev/zero of=/tmp/test_1gb.bin bs=1M count=1024`
- [ ] Upload to Dropbox
- [ ] Create migration task via Django admin
- [ ] Monitor in three terminals:
  - [ ] Terminal 1: `watch -n 1 'docker stats django-migrator-worker --no-stream'`
  - [ ] Terminal 2: Task status polling
  - [ ] Terminal 3: `docker logs -f django-migrator-worker`
- [ ] Expected results:
  - [ ] Task completes within 1 hour (3600s)
  - [ ] Memory stays under 300MB
  - [ ] Status: completed
  - [ ] No worker crashes
  - [ ] File successfully uploaded
- [ ] Status: ✅ PASS / ❌ FAIL
- [ ] Transfer time: _____ minutes
- [ ] Peak memory: _____ MB
- [ ] Notes: _________________

#### Test 8: Parallel Migration Test
- [ ] Create 3 x 500MB test files
- [ ] Upload to Dropbox
- [ ] Queue 3 migration tasks quickly
- [ ] Monitor worker resource usage
- [ ] Expected results:
  - [ ] 2 tasks run immediately (2 workers)
  - [ ] 3rd task waits in queue
  - [ ] Combined memory < 1GB
  - [ ] All tasks complete successfully
  - [ ] 3rd task auto-starts after worker frees
- [ ] Status: ✅ PASS / ❌ FAIL
- [ ] Notes: _________________

#### Test 9: Error Recovery Test
- [ ] Create 500MB test file
- [ ] Queue migration task
- [ ] Simulate network failure mid-transfer (using tc qdisc)
- [ ] Expected results:
  - [ ] Task fails gracefully
  - [ ] Status: failed
  - [ ] last_error: contains error message
  - [ ] Worker remains healthy
  - [ ] Can retry task
- [ ] Status: ✅ PASS / ❌ FAIL
- [ ] Notes: _________________

---

## Performance Validation

### Memory Usage
- [ ] Baseline (idle): _____ MB
- [ ] During 100MB: _____ MB (expected <150MB)
- [ ] During 1GB: _____ MB (expected <300MB)
- [ ] Peak observed: _____ MB (must be <512MB)
- [ ] Status: ✅ ACCEPTABLE / ❌ FAILS REQUIREMENT

### CPU Usage
- [ ] Idle: _____ %
- [ ] During transfer: _____ % (expected 2-5%)
- [ ] Peak observed: _____ % (should be <10%)
- [ ] Status: ✅ ACCEPTABLE / ❌ FAILS REQUIREMENT

### Network Throughput
- [ ] Expected: 5 Mbps (typical)
- [ ] Observed: _____ Mbps
- [ ] Stable: ✅ YES / ❌ NO
- [ ] Notes: _________________

### Task Queue
- [ ] Queue drains steadily: ✅ YES / ❌ NO
- [ ] No tasks stuck: ✅ YES / ❌ NO
- [ ] Retry mechanism works: ✅ YES / ❌ NO

---

## Logging Validation

### Check Log Output
```bash
docker logs django-migrator-worker | grep -i "migrate_file\|streaming\|error"
```

- [ ] Logs show task starting: ✅ YES / ❌ NO
- [ ] Logs show streaming: ✅ YES / ❌ NO
- [ ] Logs show task completion: ✅ YES / ❌ NO
- [ ] No error messages (for successful tasks): ✅ YES / ❌ NO
- [ ] Error messages clear (for failed tasks): ✅ YES / ❌ NO

---

## Regression Testing

### Verify Backward Compatibility
- [ ] Old download method still works: `download_file()`
- [ ] Old upload method still works: `upload_file()`
- [ ] Existing tasks can still use old methods
- [ ] No breaking changes to APIs

### Test Existing Functionality
- [ ] Indexing Dropbox files works: ✅ YES / ❌ NO
- [ ] Listing files works: ✅ YES / ❌ NO
- [ ] Getting metadata works: ✅ YES / ❌ NO
- [ ] Verification process works: ✅ YES / ❌ NO
- [ ] Retry mechanism works: ✅ YES / ❌ NO

---

## Deployment Readiness

### Final Checklist
- [ ] All unit tests pass
- [ ] All Docker tests pass
- [ ] Memory usage acceptable
- [ ] CPU usage acceptable
- [ ] Logging validated
- [ ] Backward compatibility confirmed
- [ ] No regressions detected
- [ ] Documentation complete
- [ ] Team briefed on changes
- [ ] Rollback plan in place

### Sign-Off

**Tested By:** ____________________  
**Date:** ____________________  
**Status:** ✅ READY / ❌ NOT READY  
**Issues Found:** _________________________________  
**Resolution:** _________________________________  

---

## Staging Deployment

### Pre-Deployment
- [ ] Create git tag: `git tag -a streaming-impl-v1.0 -m "Streaming implementation"`
- [ ] Push to backup: `git push --tags`
- [ ] Create backup: Database snapshot

### Deployment
- [ ] Pull latest code
- [ ] Run migrations (if any): `python manage.py migrate`
- [ ] Rebuild Docker image: `docker-compose build`
- [ ] Start services: `docker-compose up -d`
- [ ] Verify health: `docker ps` (should show healthy)
- [ ] Test endpoint: Verify admin login works

### Validation
- [ ] API responds: ✅ YES / ❌ NO
- [ ] Database accessible: ✅ YES / ❌ NO
- [ ] Worker running: ✅ YES / ❌ NO
- [ ] Logs show no errors: ✅ YES / ❌ NO

### Test on Staging
- [ ] Create 100MB test migration: ✅ PASS / ❌ FAIL
- [ ] Verify file uploaded: ✅ YES / ❌ NO
- [ ] Monitor for 1 hour: No issues observed ✅ YES / ❌ NO

---

## Production Deployment

### Pre-Deployment
- [ ] Backup production database
- [ ] Notify operations team
- [ ] Set maintenance window (if needed)
- [ ] Have rollback plan ready

### Deployment Steps
- [ ] Pull latest code
- [ ] Review changes one more time: ✅ REVIEWED / ❌ SKIP
- [ ] Build Docker images: `docker-compose build`
- [ ] Stop web service: `docker-compose stop web`
- [ ] Run migrations: `python manage.py migrate`
- [ ] Start services: `docker-compose up -d`
- [ ] Wait for health checks: 30 seconds
- [ ] Verify services healthy: `docker ps`

### Post-Deployment Validation
- [ ] Web API responds: ✅ YES / ❌ NO
- [ ] Admin panel accessible: ✅ YES / ❌ NO
- [ ] Database accessible: ✅ YES / ❌ NO
- [ ] Worker running: ✅ YES / ❌ NO
- [ ] No error messages: ✅ YES / ❌ NO

### First Week Monitoring

**Daily Checks:**
- [ ] Day 1: Memory usage normal ✅ / ⚠️ / ❌
- [ ] Day 1: CPU usage normal ✅ / ⚠️ / ❌
- [ ] Day 1: Task success rate > 95% ✅ / ⚠️ / ❌
- [ ] Day 2-3: Same checks ✅ / ⚠️ / ❌
- [ ] Day 4-7: Same checks ✅ / ⚠️ / ❌

**Performance Metrics:**
- [ ] Average 100MB time: _____ minutes
- [ ] Average 500MB time: _____ minutes
- [ ] 1GB success rate: ______ %
- [ ] Worker restart count: ______ (should be 0)
- [ ] Failed tasks: ______ (track trends)

### Issues & Resolution
If issues occur:

| Issue | Action | Status |
|-------|--------|--------|
| Memory spike | Check for stuck processes | [ ] |
| Timeout failures | Increase Q_TIMEOUT | [ ] |
| Upload failures | Check SharePoint connectivity | [ ] |
| Worker crashes | Review logs for errors | [ ] |

---

## Rollback Plan

If critical issues occur post-deployment:

```bash
# Step 1: Revert code
git revert [commit-sha]

# Step 2: Rebuild Docker
docker-compose build

# Step 3: Stop services
docker-compose down

# Step 4: Start with previous version
docker-compose up -d

# Step 5: Verify
docker ps
docker logs django-migrator-worker
```

**Rollback Time:** ~5 minutes  
**Data Loss:** None (only code)  
**Testing:** Re-run pre-deployment tests

---

## Success Criteria - Post Deployment

✅ **All Must Be True:**

1. ✅ 1GB files migrate successfully
2. ✅ Memory stays under 300MB peak
3. ✅ No worker crashes
4. ✅ Task success rate > 95%
5. ✅ No error regressions
6. ✅ Logging shows streaming in use
7. ✅ Performance metrics acceptable

**If All Met:** Deployment successful ✅  
**If Any Fails:** Begin rollback ↩️

---

## Documentation for End Users

### Share These Documents
- [ ] `documentation/STREAMING_QUICK_REFERENCE.md` - Quick start guide
- [ ] `documentation/STREAMING_ARCHITECTURE.md` - Technical details
- [ ] Link in release notes

### Notify Users
- [ ] Email notification about 1GB support
- [ ] Update status page
- [ ] Post to blog/announcements

---

## Post-Deployment Timeline

| When | Action | Owner |
|------|--------|-------|
| Day 0 | Deploy to production | DevOps |
| Day 0 | Monitor first 4 hours | DevOps + Dev |
| Day 1 | Review metrics | Dev Team |
| Day 3 | Check success rate | Product |
| Day 7 | Full evaluation | Tech Lead |
| Week 2 | Enable for all customers | Product |

---

## Sign-Off

**Deployment Date:** __________________  
**Deployed By:** __________________  
**Reviewed By:** __________________  
**Status:** ✅ COMPLETE / ❌ INCOMPLETE / ⏸️ PAUSED  

**Any Issues:** ___________________________________________________________

---

**Document Version:** 1.0  
**Last Updated:** 2025-01-09  
**Status:** READY FOR DEPLOYMENT
