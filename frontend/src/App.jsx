import { useState } from 'react'
import './App.css'

function App() {
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [scanResult, setScanResult] = useState(null)
  const [error, setError] = useState('')

  const handleFileChange = (event) => {
    setFile(event.target.files[0] || null)
    setScanResult(null)
    setError('')
  }

  const handleFileUpload = async () => {
    if (!file) {
      setError('Please select a PDF file first.')
      return
    }

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Please select a PDF file.')
      return
    }

    setUploading(true)
    setScanResult(null)
    setError('')

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch(
        'https://jobproof-backend.onrender.com/scan-pdf',
        {
          method: 'POST',
          body: formData,
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'PDF scanning failed.')
      }

      setScanResult(data)

    } catch (err) {
      setError(err.message || 'Unable to connect to the backend.')
    } finally {
      setUploading(false)
    }
  }

  const analysis = scanResult?.analysis
  const geminiAnalysis = scanResult?.gemini_analysis

  const riskColor =
    analysis?.risk_level === 'High'
      ? '#dc5555'
      : analysis?.risk_level === 'Medium'
        ? '#d18b25'
        : '#29966b'

  return (
    <div className="app">

      {/* NAVIGATION */}

      <nav className="navbar">
        <a href="#" className="brand">
          <span className="brand-icon">J</span>
          JobProof<span className="brand-dot">.</span>
        </a>

        <div className="nav-links">
          <a href="#features">Features</a>
          <a href="#how-it-works">How it works</a>
          <a href="#about">About</a>
        </div>

        <a href="#scanner" className="nav-button">
          Check an offer ↗
        </a>
      </nav>

      <main>

        {/* HERO SECTION */}

        <section className="hero">
          <div className="hero-content">

            <div className="eyebrow">
              <span className="status-dot"></span>
              YOUR CAREER. YOUR SAFETY.
            </div>

            <h1>
              Don't just chase
              <br />
              opportunities.
              <br />
              <span>Verify them.</span>
            </h1>

            <p className="hero-description">
              Fake job offers shouldn't cost you your money,
              personal information or dreams. Let JobProof
              help you verify before you apply.
            </p>

            <div className="hero-actions">
              <a href="#scanner" className="primary-button">
                Scan a job offer <span>→</span>
              </a>

              <a href="#how-it-works" className="secondary-button">
                How it works
              </a>
            </div>

            <div className="trust-note">
              <span>✓</span> Evidence-based recruitment verification
            </div>

          </div>

          <div className="hero-visual">
            <div className="orbit orbit-one"></div>
            <div className="orbit orbit-two"></div>

            <div className="shield-card">
              <div className="shield-symbol">✓</div>
              <span className="shield-caption">
                JOBPROOF PROTECTION
              </span>
              <h3>Verify before<br />you trust.</h3>
              <p>Make informed career decisions.</p>
            </div>

            <div className="floating-card floating-top">
              <span className="mini-icon">✓</span>
              <div>
                <strong>Smart analysis</strong>
                <small>AI-powered checks</small>
              </div>
            </div>

            <div className="floating-card floating-bottom">
              <span className="mini-icon warning">!</span>
              <div>
                <strong>Spot warning signs</strong>
                <small>Know what to look for</small>
              </div>
            </div>
          </div>
        </section>

        {/* PROBLEM STRIP */}

        <section className="problem-strip" id="about">
          <p>
            A job opportunity should open doors, not put you at risk.
          </p>
          <span>VERIFY. UNDERSTAND. APPLY WITH CONFIDENCE.</span>
        </section>

        {/* FEATURES */}

        <section className="features section" id="features">

          <div className="section-heading">
            <span className="eyebrow">WHAT JOBPROOF DOES</span>

            <h2>Every opportunity deserves a closer look.</h2>

            <p>
              Tools that help you examine job offers and understand
              potential recruitment risks.
            </p>
          </div>

          <div className="feature-grid">

            <article className="feature-card">
              <div className="feature-icon purple">⌕</div>
              <h3>AI Job Offer Scanner</h3>
              <p>
                Analyse job descriptions, offer letters, PDFs
                and recruitment information.
              </p>
            </article>

            <article className="feature-card">
              <div className="feature-icon green">◎</div>
              <h3>Company Verification</h3>
              <p>
                Examine company websites, email domains
                and recruiter information.
              </p>
            </article>

            <article className="feature-card">
              <div className="feature-icon orange">⚠</div>
              <h3>Scam Detection</h3>
              <p>
                Identify warning signs such as registration fees,
                unrealistic salaries and suspicious requests.
              </p>
            </article>

            <article className="feature-card">
              <div className="feature-icon blue">▤</div>
              <h3>Explainable Risk Report</h3>
              <p>
                Understand risk indicators, verification results
                and recommended safety precautions.
              </p>
            </article>

          </div>
        </section>

        {/* PDF SCANNER */}

        <section className="scanner-section" id="scanner">

          <div className="scanner-content">

            <span className="eyebrow">TAKE THE FIRST STEP</span>

            <h2>Have an offer? Let's take a closer look.</h2>

            <p>
              Upload your job offer PDF to extract information
              and identify potential recruitment warning signs.
            </p>

            <label className="upload-area">

              <span className="upload-icon">↑</span>

              <strong>
                {file ? file.name : 'Choose your job offer'}
              </strong>

              <small>
                {file
                  ? 'File selected successfully'
                  : 'PDF files only • Maximum 10 MB'}
              </small>

              <input
                type="file"
                accept=".pdf,application/pdf"
                onChange={handleFileChange}
              />

            </label>

            <button
              className="primary-button scan-button"
              onClick={handleFileUpload}
              disabled={uploading}
            >
              {uploading ? 'Scanning...' : 'Continue to verification →'}
            </button>

            {uploading && (
              <p>Analysing your document. Please wait...</p>
            )}

            {error && (
              <div className="scan-result">
                <h3>Scanning Error</h3>
                <p style={{ color: 'red' }}>{error}</p>
              </div>
            )}

            {/* SCAN RESULTS */}

            {scanResult && (

              <div className="scan-result">

                <h3>PDF Scanned Successfully!</h3>

                <p>
                  <strong>File:</strong> {scanResult.filename}
                </p>

                <p>
                  <strong>Total Characters:</strong>{' '}
                  {scanResult.total_characters}
                </p>

                {/* RULE-BASED ANALYSIS */}

                {analysis && (

                  <div style={{
                    marginTop: '28px',
                    padding: '24px',
                    border: '1px solid #dce5df',
                    borderRadius: '14px',
                    background: '#ffffff',
                    textAlign: 'left'
                  }}>

                    <h2>JobProof Risk Assessment</h2>

                    <div style={{ margin: '20px 0' }}>

                      <p><strong>Risk Level</strong></p>

                      <h1 style={{
                        color: riskColor,
                        fontSize: '32px',
                        margin: '8px 0'
                      }}>
                        {analysis.risk_level} Risk
                      </h1>

                    </div>

                    <p>
                      <strong>Risk Score:</strong>{' '}
                      {analysis.risk_score}/100
                    </p>

                    <div style={{
                      height: '10px',
                      background: '#e8ece9',
                      borderRadius: '10px',
                      overflow: 'hidden',
                      margin: '12px 0 20px'
                    }}>

                      <div style={{
                        width: `${analysis.risk_score}%`,
                        height: '100%',
                        background: riskColor,
                        borderRadius: '10px'
                      }} />

                    </div>

                    <p>
                      <strong>Warning Indicators Found:</strong>{' '}
                      {analysis.total_indicators}
                    </p>

                    <h3 style={{ marginTop: '24px' }}>
                      Suspicious Indicators
                    </h3>

                    {analysis.detected_issues.length > 0 ? (

                      analysis.detected_issues.map((issue, index) => (

                        <div key={index} style={{
                          padding: '16px',
                          marginTop: '12px',
                          border: '1px solid #e3e8e4',
                          borderRadius: '10px'
                        }}>

                          <h4>{issue.category}</h4>

                          <p>{issue.description}</p>

                          <p>
                            <strong>Matched evidence:</strong>{' '}
                            {issue.evidence.join(', ')}
                          </p>

                          <small>
                            Risk points: {issue.points}
                          </small>

                        </div>

                      ))

                    ) : (

                      <p>
                        No suspicious phrases from the current
                        detection rules were found.
                      </p>

                    )}

                    <p style={{
                      marginTop: '20px',
                      fontSize: '13px',
                      color: '#65716a'
                    }}>
                      {analysis.disclaimer}
                    </p>

                  </div>

                )}

                {/* GEMINI AI ANALYSIS */}

                <div style={{
                  marginTop: '28px',
                  padding: '24px',
                  border: '1px solid #dce5df',
                  borderRadius: '14px',
                  background: '#ffffff',
                  textAlign: 'left'
                }}>

                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '10px',
                    marginBottom: '18px'
                  }}>

                    <span style={{
                      fontSize: '24px'
                    }}>
                      ✦
                    </span>

                    <h2 style={{ margin: 0 }}>
                      Gemini AI Analysis
                    </h2>

                  </div>

                  {geminiAnalysis?.status === 'success' ? (

                    <>

                      <div style={{
                        padding: '10px 14px',
                        background: '#eaf5ef',
                        color: '#24764d',
                        borderRadius: '8px',
                        display: 'inline-block',
                        fontSize: '13px',
                        fontWeight: '600',
                        marginBottom: '16px'
                      }}>
                        AI analysis completed
                      </div>

                      <div style={{
                        whiteSpace: 'pre-wrap',
                        overflowWrap: 'anywhere',
                        lineHeight: '1.7',
                        color: '#26332c'
                      }}>
                        {geminiAnalysis.report}
                      </div>

                    </>

                  ) : (

                    <div style={{
                      padding: '16px',
                      background: '#fff6e8',
                      borderRadius: '10px',
                      color: '#80551b'
                    }}>

                      <strong>AI analysis unavailable</strong>

                      <p>
                        {geminiAnalysis?.report ||
                          'Gemini analysis was not returned by the backend.'}
                      </p>

                      <small>
                        Your rule-based risk assessment is still available.
                      </small>

                    </div>

                  )}

                  <p style={{
                    marginTop: '20px',
                    fontSize: '13px',
                    color: '#65716a'
                  }}>
                    AI-generated observations are preliminary.
                    Independently verify company and recruiter details
                    before making employment decisions.
                  </p>

                </div>

                {/* EXTRACTED PDF TEXT */}

                <h3 style={{ marginTop: '28px' }}>
                  Extracted PDF Text
                </h3>

                <pre style={{
                  whiteSpace: 'pre-wrap',
                  overflowWrap: 'anywhere',
                  textAlign: 'left',
                  maxHeight: '450px',
                  overflowY: 'auto',
                  padding: '15px',
                  background: '#f4f6f4',
                  borderRadius: '10px'
                }}>
                  {scanResult.extracted_text}
                </pre>

              </div>

            )}

            <small className="disclaimer">
              Preliminary automated assessment. Results do not
              independently prove fraud or legitimacy.
            </small>

          </div>
        </section>

        {/* HOW IT WORKS */}

        <section className="how-section section" id="how-it-works">

          <div className="section-heading">

            <span className="eyebrow">SIMPLE PROCESS</span>

            <h2>Three steps towards safer applications.</h2>

          </div>

          <div className="steps-grid">

            <div className="step">
              <span>01</span>
              <h3>Submit</h3>
              <p>
                Provide a job offer, recruitment link or job details.
              </p>
            </div>

            <div className="step">
              <span>02</span>
              <h3>Analyse</h3>
              <p>
                Examine information and look for suspicious patterns.
              </p>
            </div>

            <div className="step">
              <span>03</span>
              <h3>Understand</h3>
              <p>
                Review evidence, warning signs and safety recommendations.
              </p>
            </div>

          </div>
        </section>

      </main>

      {/* FOOTER */}

      <footer className="footer">

        <a href="#" className="brand">
          <span className="brand-icon">J</span>
          JobProof<span className="brand-dot">.</span>
        </a>

        <p>
          Verify before you apply. Make every opportunity count.
        </p>

        <span>© 2026 JobProof</span>

      </footer>

    </div>
  )
}

export default App