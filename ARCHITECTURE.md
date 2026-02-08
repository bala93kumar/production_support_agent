# System Architecture

## 🏗️ High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          DATABRICKS PRODUCTION SUPPORT AGENT                 │
└─────────────────────────────────────────────────────────────────────────────┘

                                   ┌──────────────────┐
                                   │  Databricks API  │
                                   │   (Job Monitoring)
                                   └────────┬─────────┘
                                            │
                    ┌───────────────────────┼───────────────────────┐
                    │                       │                       │
                    ↓                       ↓                       ↓
        ┌──────────────────────┐  ┌──────────────────────┐  ┌──────────────────┐
        │ Get Failed Jobs      │  │ Get Job Run Details  │  │ Retry Job Run    │
        │ (in time window)     │  │ (error messages)     │  │ (with backoff)   │
        └──────────────────────┘  └──────────────────────┘  └──────────────────┘
                    │                       │                       │
                    └───────────────────────┼───────────────────────┘
                                            │
                                            ↓
                    ┌───────────────────────────────────────────────┐
                    │   AIProductionSupportAgent                    │
                    │   (Main Orchestrator)                         │
                    │   - run_agent()                               │
                    │   - process failed jobs                       │
                    │   - coordinate all components                 │
                    └───────────────────────┬───────────────────────┘
                                            │
                    ┌───────────────────────┼───────────────────────┐
                    │                       │                       │
                    ↓                       ↓                       ↓
        ┌─────────────────────┐  ┌──────────────────────┐  ┌──────────────────┐
        │ HybridErrorAnalyzer │  │ EmailHandler         │  │ Database Logger  │
        │ (Decision Router)    │  │ (Notifications)      │  │ (Tracking)       │
        └──────────┬───────────┘  └──────────────────────┘  └──────────────────┘
                   │
        ┌──────────┴────────────┐
        │                       │
        ↓                       ↓
    FAST PATH            ACCURATE PATH
    (Quick Rules)        (Azure OpenAI)
        │                       │
        ↓                       ↓
┌──────────────────┐  ┌────────────────────────┐
│ ErrorAnalyzer    │  │ AIErrorAnalyzer        │
│ (Pattern Match)  │  │ (Azure OpenAI API)     │
│                  │  │                        │
│ • Check patterns │  │ • Create prompt        │
│ • 1ms response   │  │ • Call Azure OpenAI    │
│ • $0 cost        │  │ • Parse response       │
│ • 60% of cases   │  │ • 2-5s response       │
│                  │  │ • $0.01-0.05 cost     │
│                  │  │ • 40% of cases        │
└──────────────────┘  └────────────────────────┘
        │                       │
        └──────────┬────────────┘
                   │
                   ↓
        ┌──────────────────────────────┐
        │  Decision & Action Execution │
        └──────────┬───────────────────┘
                   │
        ┌──────────┼──────────┬────────────────┐
        ↓          ↓          ↓                ↓
    RETRY JOB  SEND EMAIL  ADJUST & RERUN  MANUAL REVIEW
        │          │          │                │
        ↓          ↓          ↓                ↓
    ┌────────┐ ┌──────┐ ┌──────────┐  ┌──────────────┐
    │Resubmit│ │Alert │ │New Run   │  │Flag for      │
    │Job     │ │Source│ │with New  │  │Ops Review    │
    │        │ │Team  │ │Params    │  │              │
    └────────┘ └──────┘ └──────────┘  └──────────────┘
        │          │          │                │
        └──────────┴──────────┴────────────────┘
                   │
                   ↓
        ┌──────────────────────────────┐
        │  Execution Summary & Report  │
        │  - Total jobs processed      │
        │  - Actions taken per type    │
        │  - Analysis method used      │
        │  - Success rate              │
        └──────────────────────────────┘
```

---

## 📊 Component Interaction Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            DATA FLOW SEQUENCE                                │
└─────────────────────────────────────────────────────────────────────────────┘

Step 1: MONITORING
───────────────────
   Agent queries Databricks API for failed jobs
   │
   ├─ Filters by time window (e.g., last 60 minutes)
   ├─ Extracts: Job ID, Job Name, Error Message
   └─ Returns list of failed jobs


Step 2: ERROR RETRIEVAL
───────────────────────
   For each failed job:
   │
   ├─ Get detailed run information
   ├─ Extract full error stack trace
   ├─ Capture job configuration
   └─ Collect context (source, parameters)


Step 3: ERROR ANALYSIS (HYBRID APPROACH)
─────────────────────────────────────────
   HybridErrorAnalyzer routes to optimal analyzer
   │
   ├─ Fast Path (60% of errors):
   │  ├─ ErrorAnalyzer.analyze()
   │  ├─ Pattern matching (1ms)
   │  ├─ Cost: $0
   │  └─ Categories: file_missing, timeout, known_patterns
   │
   └─ AI Path (40% of errors):
      ├─ AIErrorAnalyzer.analyze_error_with_ai()
      ├─ Send to Azure OpenAI API
      ├─ Azure OpenAI returns: category, action, reasoning
      ├─ Response time: 2-5 seconds
      └─ Cost: $0.01-0.05 per analysis


Step 4: AI ANALYSIS DETAILS
────────────────────────────
   When AI is triggered:
   │
   ├─ Create intelligent prompt with error context
   ├─ Call: self.client.messages.create()
   │        └─ Model: gpt-4-turbo (Azure OpenAI)
   │        └─ Max tokens: 1024
   │        └─ System: Production support expert
   │
   ├─ Azure OpenAI analyzes and returns JSON:
   │  ├─ category (source_file_missing|transient_error|parameter_error|unknown)
   │  ├─ confidence (0.0-1.0)
   │  ├─ action (retry|send_email|adjust_and_rerun|manual_review)
   │  ├─ reasoning (detailed explanation)
   │  ├─ root_cause (identified problem)
   │  ├─ recommended_fix (specific solution)
   │  ├─ severity (low|medium|high|critical)
   │  └─ suggested_parameters (if applicable)
   │
   └─ Parse and validate response


Step 5: ACTION DECISION
───────────────────────
   Based on error analysis result:
   │
   ├─ IF category == "source_file_missing"
   │  └─> SEND EMAIL to source team
   │
   ├─ IF category == "transient_error"
   │  └─> RETRY job with backoff
   │
   ├─ IF category == "parameter_error"
   │  └─> ADJUST parameters + RERUN
   │
   └─ IF category == "unknown" OR low confidence
      └─> ESCALATE for manual review


Step 6: ACTION EXECUTION
────────────────────────
   Execute the determined action:
   │
   ├─ RETRY: Resubmit job to Databricks
   │         └─ Exponential backoff (retry_delay * attempt)
   │
   ├─ SEND EMAIL: EmailHandler sends notification
   │              └─ To: source_team_email
   │              └─ Body: Error details + file info
   │
   ├─ ADJUST & RERUN: Apply suggested parameters
   │                  └─ Modify job configuration
   │                  └─ Rerun with new parameters
   │
   └─ ESCALATE: Log for manual review
               └─ Flag in database
               └─ Alert Ops team


Step 7: REPORTING
─────────────────
   Generate execution summary:
   │
   ├─ Total jobs processed
   ├─ Actions taken (retry count, emails sent, etc.)
   ├─ Analysis method used (rule-based vs AI-powered)
   ├─ Success metrics
   └─ Costs incurred (if tracking AI usage)
```

---

## 🔄 Error Analysis Decision Tree

```
                    ┌──────────────────────┐
                    │  Error Message       │
                    │  Received            │
                    └──────────┬───────────┘
                               │
                               ↓
                    ┌──────────────────────┐
                    │  Try Quick Rules?    │
                    │  (HybridAnalyzer)    │
                    └──────────┬───────────┘
                               │
                    ┌──────────┴──────────┐
                    │                     │
                    ↓                     ↓
                 MATCH              NO MATCH
                    │                     │
                    ↓                     ↓
         ┌─────────────────┐  ┌──────────────────────┐
         │ Return quick    │  │ Use Azure OpenAI?    │
         │ result          │  │ (if available)       │
         │ (1ms, $0)       │  └──────────┬───────────┘
         └────────┬────────┘             │
                  │          ┌──────────┴──────────┐
                  │          │                     │
                  │          ↓                     ↓
                  │       YES (AI)            NO (Fallback)
                  │          │                     │
                  │          ↓                     ↓
                  │  ┌──────────────────┐  ┌──────────────────┐
                  │  │ Send to Azure    │  │ Return fallback  │
                  │  │ • Create prompt  │  │ pattern result   │
                  │  │ • API call (2-5s)│  │ (safe default)   │
                  │  │ • Parse response │  │                  │
                  │  │ • Validate JSON  │  │                  │
                  │  └────────┬─────────┘  └────────┬─────────┘
                  │           │                     │
                  └───────────┬─────────────────────┘
                              │
                              ↓
                    ┌──────────────────────┐
                    │ Consolidated Result  │
                    │ category + action    │
                    │ + reasoning          │
                    └──────────┬───────────┘
                               │
                    ┌──────────┴──────────────┐
                    │                        │
                    ↓                        ↓
            HIGH CONFIDENCE         LOW CONFIDENCE
            (>0.7)                  (<0.7)
                    │                        │
                    ↓                        ↓
            Execute action          Escalate to
            immediately             manual review
```

---

## 📁 Directory Structure

```
production-support-agent/
│
├── src/
│   ├── __init__.py                      # Package init
│   ├── agent.py                         # Original rule-based agent
│   ├── ai_agent.py                      # NEW: AI-powered agent orchestrator
│   │   └─ AIProductionSupportAgent
│   │      ├─ run_agent()
│   │      ├─ _process_failed_job_with_ai()
│   │      ├─ _handle_retry()
│   │      ├─ _handle_source_file_missing()
│   │      ├─ _handle_parameter_adjustment()
│   │      └─ _generate_summary()
│   │
│   ├── error_analyzer.py                # Rule-based fallback
│   │   └─ ErrorAnalyzer
│   │      ├─ analyze()
│   │      ├─ _extract_category()
│   │      └─ _extract_details()
│   │
│   ├── ai_analyzer.py                   # NEW: AI-powered analysis
│   │   ├─ AIErrorAnalyzer
│   │   │  ├─ analyze_error_with_ai()    ← Azure OpenAI API called here
│   │   │  ├─ _create_analysis_prompt()
│   │   │  └─ _parse_ai_response()
│   │   │
│   │   └─ HybridErrorAnalyzer           # Routes between fast/AI paths
│   │      └─ analyze()
│   │         ├─ Try quick rules
│   │         └─ Fallback to AI if needed
│   │
│   ├── databricks_client.py             # Databricks API wrapper
│   │   └─ DatabricksClient
│   │      ├─ get_failed_jobs()
│   │      ├─ get_job_run_details()
│   │      ├─ retry_job_run()
│   │      └─ run_job_with_parameters()
│   │
│   └── email_handler.py                 # Email notifications
│       └─ EmailHandler
│          ├─ send_source_file_missing_alert()
│          ├─ send_job_retry_notification()
│          └─ send_parameter_adjustment_notification()
│
├── config/
│   └── config.yaml                      # Configuration (settings, patterns, emails)
│
├── notebooks/
│   └── production_support_agent.py      # Standalone Databricks notebook
│
├── tests/
│   ├── test_error_analyzer.py
│   ├── test_ai_analyzer.py
│   ├── test_databricks_client.py
│   └── test_email_handler.py
│
├── ARCHITECTURE.md                      # THIS FILE
├── README.md                            # Full documentation
├── QUICKSTART.md                        # Quick start guide
├── AI_INTEGRATION_GUIDE.md              # AI details
├── AI_SUMMARY.md                        # AI summary
├── requirements.txt                     # Dependencies
├── .env.example                         # Environment template
└── .gitignore                           # Git exclusions
```

---

## 🔗 Component Relationships

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           COMPONENT DEPENDENCIES                             │
└─────────────────────────────────────────────────────────────────────────────┘

                        AIProductionSupportAgent
                                  │
                    ┌─────────────┼─────────────┐
                    │             │             │
                    ↓             ↓             ↓
          DatabricksClient   HybridErrorAnalyzer   EmailHandler
                    │             │                      │
                    │    ┌────────┴────────┐             │
                    │    │                 │             │
                    │    ↓                 ↓             │
                    │  ErrorAnalyzer   AIErrorAnalyzer   │
                    │  (fallback)      (Azure OpenAI API) │
                    │                      │             │
                    │                      ↓             │
                    │                Azure OpenAI SDK   │
                    │                (Azure OpenAI API) │
                    │                                    │
                    └────────────────┬───────────────────┘
                                     │
                                     ↓
                              Databricks API
                              
                              
                    
┌─────────────────────────────────────────────────────────────────────────────┐
│                        DATA FLOW ARCHITECTURE                                │
└─────────────────────────────────────────────────────────────────────────────┘

                    External Systems
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ↓                  ↓                  ↓
   Databricks API    Azure OpenAI        SMTP Server
   (Retrieve jobs)   (Error Analysis)  (Send emails)
        │                  │                  │
        └──────────────────┼──────────────────┘
                           │
                           ↓
                ┌──────────────────────┐
                │  AIProductionSupport │
                │  Agent (Core)        │
                └──────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ↓                  ↓                  ↓
   Configuration        Logging            Database/Files
   (config.yaml)    (structured logs)   (tracking results)
```

---

## 🚀 Execution Flow Timeline

```
TIME → 
  │
  ├─ T+0ms:    Agent starts, reads configuration
  │
  ├─ T+50ms:   Query Databricks API for failed jobs (last 60 min)
  │            └─ Returns: job_id, job_name, error_message
  │
  ├─ T+200ms:  For each failed job:
  │
  │  ├─ T+200ms: Get detailed job run information
  │  │            └─ Full error stack trace + context
  │  │
  │  ├─ T+250ms: Quick pattern check (HybridAnalyzer)
  │  │            │
  │  │            ├─ IF matches quick rule (60% cases)
  │  │            │  └─ T+252ms: Return fast result (2ms)
  │  │            │
  │  │            └─ IF no match (40% cases)
  │  │               └─ T+252ms: Send to Azure OpenAI API
  │  │
    │  ├─ T+252ms to T+5000ms:  Azure OpenAI API processing
  │  │                         └─ 2-5 second response time
  │  │
    │  ├─ T+5000ms: Receive Azure OpenAI response + parse JSON
  │  │
  │  ├─ T+5050ms: Execute action (based on decision)
  │  │             ├─ Retry: 200ms (queue job)
  │  │             ├─ Email: 500ms (send via SMTP)
  │  │             ├─ Adjust: 300ms (update + rerun)
  │  │             └─ Escalate: 100ms (log + alert)
  │  │
  │  └─ T+5100ms: Log result for this job
  │
  ├─ T+30000ms: Process remaining jobs (parallelizable)
  │
  ├─ T+35000ms: Generate execution summary
  │
  └─ T+35100ms: Complete + report results
```

---

## 💾 Data Structures

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           KEY DATA MODELS                                    │
└─────────────────────────────────────────────────────────────────────────────┘

FAILED JOB OBJECT:
{
    "job_id": 123,
    "job_name": "daily_etl",
    "run_id": 456,
    "error_message": "Column 'customer_id' does not exist",
    "state": "INTERNAL_ERROR",
    "start_time": 1707300000,
    "end_time": 1707303600
}

ERROR ANALYSIS RESULT (Fast Path):
{
    "category": "source_file_missing",
    "action": "send_email",
    "confidence": 0.95,
    "method": "rule_based",
    "details": {
        "missing_file": "data.csv",
        "source_team": "source-team@company.com"
    }
}

ERROR ANALYSIS RESULT (AI Path):
{
    "category": "parameter_error",
    "action": "adjust_and_rerun",
    "confidence": 0.92,
    "reasoning": "Schema mismatch detected - column 'customer_id' missing",
    "root_cause": "Source data structure differs from job expectations",
    "recommended_fix": "Enable schema inference",
    "severity": "high",
    "method": "ai_powered",
    "suggested_parameters": {
        "enable_schema_inference": true,
        "schema_columns": ["customer_id", "product_id", ...]
    },
    "ai_model": "gpt-4-turbo"
}

EXECUTION SUMMARY:
{
    "total_jobs_processed": 5,
    "actions_taken": {
        "retry": 2,
        "send_email": 1,
        "adjust_and_rerun": 1,
        "manual_review": 1
    },
    "analysis_methods": {
        "rule_based": 3,
        "ai_powered": 2
    },
    "total_time_ms": 35100,
    "costs": {
        "ai_api_calls": 2,
        "api_cost_usd": 0.08
    },
    "timestamp": "2026-02-07T15:30:00Z"
}
```

---

## 🔒 Security Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            SECURITY FLOW                                     │
└─────────────────────────────────────────────────────────────────────────────┘

External Secrets Management
    │
    ├─ DATABRICKS_TOKEN (Environment Variable)
    ├─ AZURE_OPENAI_API_KEY (Environment Variable)
    ├─ AZURE_OPENAI_ENDPOINT (Environment Variable)
    └─ EMAIL_PASSWORD (Environment Variable)
        │
        ├─ NOT hardcoded in source
        ├─ NOT logged or printed
        └─ NOT exposed in error messages
            │
            ↓
    Agent Initialization
    │
    ├─ Load environment variables
    ├─ Initialize API clients with secrets
    ├─ Verify credentials work
    └─ Begin secure operation
        │
        ↓
    API Communications (TLS/HTTPS)
    │
    ├─ Databricks API: HTTPS only
    ├─ Azure OpenAI API: HTTPS + API key authentication
    ├─ SMTP: TLS/SSL encryption
    └─ Never send secrets in requests
        │
        ↓
    Data Privacy
    │
    ├─ Error messages: Anonymize sensitive data
    ├─ Logs: Don't log credentials
    ├─ Email: Use templated messages
    └─ Database: Encrypt sensitive fields
```

---

## 📊 Performance Characteristics

```
Operation                  Time        Cost        Notes
─────────────────────────────────────────────────────────
Query Failed Jobs          ~50ms       Free        Databricks API
Get Job Details            ~100ms      Free        Per job
Pattern Analysis (Quick)   ~1ms        $0          In-process
Azure OpenAI API Call      ~2-5s       $0.01-0.05  Per complex error
Parse Response             ~20ms       Free        Local JSON parsing
Send Email                 ~500ms      Free/paid   SMTP server dependent
Retry Job                  ~200ms      Free        Queue to Databricks
Full Cycle (1 job)         ~5.5s       ~$0.01      If AI used
Full Cycle (1 job)         ~200ms      $0          If rules only
5 Jobs (mixed)             ~25s        ~$0.04      Estimated
─────────────────────────────────────────────────────────

Throughput:
- Quick rules: 1000+ jobs/second
- AI analysis: 12 jobs/second (with API latency)
- Hybrid: 50-100 jobs/minute effective
```

---

## 🎯 Design Principles

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            DESIGN PRINCIPLES                                 │
└─────────────────────────────────────────────────────────────────────────────┘

1. HYBRID APPROACH
   └─ Fast path for obvious errors (rules)
   └─ Accurate path for complex errors (AI)
   └─ Balance speed, cost, and accuracy

2. GRACEFUL DEGRADATION
   └─ Works without AI (uses rules)
   └─ Works without email (logs alert)
   └─ Works without external APIs (local decisions)

3. ZERO-TRUST API INTERACTIONS
   └─ Validate all external API responses
   └─ Handle timeouts gracefully
   └─ Implement retry logic with backoff

4. COST OPTIMIZATION
   └─ Only use AI for 40% of cases (complex errors)
   └─ Cache common patterns
   └─ Monitor API usage and costs

5. OBSERVABILITY
   └─ Log all decisions and reasoning
   └─ Track which method was used
   └─ Generate execution summaries
   └─ Alert on failures

6. EXTENSIBILITY
   └─ Plugin architecture for new analyzers
   └─ Configurable error patterns
   └─ Customizable actions
   └─ Support for custom handlers
```

---

## 📈 System Scalability

```
Scenario: 100 failed jobs/hour

Option A: Sequential Processing
- Time: 100 jobs × 250ms avg = 25 seconds
- Throughput: 14,400 jobs/day ✓

Option B: Parallel Processing (5 workers)
- Time: 100 jobs / 5 workers = 5 seconds
- Throughput: 72,000 jobs/day ✓

Bottlenecks:
- Azure OpenAI rate limits: 100 requests/min
- Databricks API: 15 requests/sec
- SMTP server: Depends on provider

Solutions:
- Queue management for AI calls
- Batch Databricks operations
- Connection pooling for SMTP
- Load balancing across workers
```

---

**Architecture Version**: 2.0 (AI-Enhanced)  
**Last Updated**: February 2026  
**Status**: Production Ready
