import { useState } from 'react'
import './App.css'

const API_URL = 'http://127.0.0.1:8000/assessment'

const steps = [
  'Patient Information',
  'Cancer Information',
  'Treatment Information',
  'Symptom Details',
  'Symptoms Checklist',
  'Support Requirements',
  'Review & Submit',
]

const treatments = [
  'Chemoradiation',
  'Chemotherapy',
  'Chemotherapy + Immunotherapy',
  'Chemotherapy + Radiation therapy',
  'Chemotherapy + Targeted therapy',
  'Follow-up only (treatment completed)',
  'Hormone therapy',
  'Immunotherapy',
  'Not started yet (newly diagnosed)',
  'Palliative / supportive care',
  'Radiation therapy',
  'Surgery (lobectomy or segmentectomy)',
  'Surgery (lumpectomy)',
  'Surgery (mastectomy)',
  'Targeted therapy (EGFR/ALK)',
  'Targeted therapy (HER2)',
]

const symptoms = [
  'Fatigue',
  'Shortness of breath',
  'Nausea',
  'Bone pain',
  'Weight loss',
  'Anxiety or low mood',
  'Loss of appetite',
  'Persistent cough',
  'Sleep difficulty',
  'Breast lump',
  'Breast pain',
  'Chest pain',
  'Tingling or numbness in hands/feet',
  'Shoulder stiffness',
  'Arm swelling (lymphedema)',
  'Skin changes or redness',
  'Hair loss',
  'Coughing up blood',
  'Wheezing',
  'Recurrent chest infections',
  'Hot flashes',
  'Hoarseness',
  'Difficulty swallowing',
  'Skin rash',
  'Nipple discharge',
  'Joint or muscle pain',
]

const initialForm = {
  age_years: '',
  city: '',
  cancer_type: '',
  cancer_stage: '',
  current_treatment: '',
  symptom_severity: '',
  symptom_duration: '',
  symptom_frequency: '',
  needs_caregiver_support: '',
  has_transport_to_hospital: '',
  ...Object.fromEntries(symptoms.map((s) => [s, 0])),
}

function App() {
  const [page, setPage] = useState('home')
  const [step, setStep] = useState(1)
  const [formData, setFormData] = useState(initialForm)
  const [errors, setErrors] = useState({})
  const [submitted, setSubmitted] = useState(false)

  const [loading, setLoading] = useState(false)
  const [apiError, setApiError] = useState('')
  const [apiResult, setApiResult] = useState(null)

  const [patientLocation, setPatientLocation] = useState(null)
  const [locationLoading, setLocationLoading] = useState(false)
  const [locationMessage, setLocationMessage] = useState('')

  const updateField = (name, value) => {
    setFormData((prev) => ({ ...prev, [name]: value }))
    setErrors((prev) => ({ ...prev, [name]: '' }))
  }

  const getCurrentLocation = () => {
    if (!navigator.geolocation) {
      setLocationMessage('Your browser does not support location access.')
      return
    }

    setLocationLoading(true)
    setLocationMessage('Requesting your location...')

    navigator.geolocation.getCurrentPosition(
      (position) => {
        setPatientLocation({
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
        })
        setLocationMessage('Location captured successfully!')
        setLocationLoading(false)
      },
      (error) => {
        let message = 'Unable to access your location.'

        if (error.code === 1) {
          message = 'Location permission denied. You can continue without it.'
        } else if (error.code === 2) {
          message = 'Your location is currently unavailable.'
        } else if (error.code === 3) {
          message = 'Location request timed out. Please try again.'
        }

        setLocationMessage(message)
        setLocationLoading(false)
      },
      {
        enableHighAccuracy: true,
        timeout: 10000,
        maximumAge: 60000,
      }
    )
  }

  const startAssessment = () => {
    setPage('assessment')
    setStep(1)
    setSubmitted(false)
    setApiError('')
    setApiResult(null)
  }

  const goHome = () => setPage('home')

  const validateStep = () => {
    const newErrors = {}

    if (step === 1) {
      const age = Number(formData.age_years)
      const city = formData.city.trim()

      if (
        !formData.age_years ||
        !Number.isInteger(age) ||
        age < 1 ||
        age > 120
      ) {
        newErrors.age_years = 'Enter a valid age between 1 and 120.'
      }

      if (!/^[A-Za-z][A-Za-z .'-]{1,99}$/.test(city)) {
        newErrors.city = 'Please enter a valid city name.'
      }
    }

    if (step === 2) {
      if (!formData.cancer_type) {
        newErrors.cancer_type = 'Please select the cancer type.'
      }

      if (!formData.cancer_stage) {
        newErrors.cancer_stage = 'Please select the cancer stage.'
      }
    }

    if (step === 3 && !formData.current_treatment) {
      newErrors.current_treatment = 'Please select the current treatment.'
    }

    if (step === 4) {
      if (!formData.symptom_severity) {
        newErrors.symptom_severity = 'Please select symptom severity.'
      }

      if (!formData.symptom_duration) {
        newErrors.symptom_duration = 'Please select symptom duration.'
      }

      if (!formData.symptom_frequency) {
        newErrors.symptom_frequency = 'Please select symptom frequency.'
      }
    }

    if (step === 6) {
      if (!formData.needs_caregiver_support) {
        newErrors.needs_caregiver_support = 'Please select an option.'
      }

      if (!formData.has_transport_to_hospital) {
        newErrors.has_transport_to_hospital = 'Please select an option.'
      }
    }

    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  const nextStep = () => {
    if (!validateStep()) return
    setStep((prev) => Math.min(prev + 1, 7))
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const previousStep = () => {
    setErrors({})
    setStep((prev) => Math.max(prev - 1, 1))
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const handleSubmit = async (event) => {
    event.preventDefault()

    if (!validateStep()) return

    setLoading(true)
    setApiError('')
    setApiResult(null)

    try {
      const { city, age_years, ...patientFields } = formData

      const payload = {
        city: city.trim(),
        patient: {
          age_years: Number(age_years),
          ...patientFields,
        },
        latitude: patientLocation?.latitude ?? null,
        longitude: patientLocation?.longitude ?? null,
      }

      const response = await fetch(API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      })

      const result = await response.json()

      if (!response.ok) {
        const message =
          typeof result.detail === 'string'
            ? result.detail
            : JSON.stringify(result.detail || result)

        throw new Error(message || 'Assessment submission failed.')
      }

      console.log('API response:', result)

      setApiResult(result)
      setSubmitted(true)
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (error) {
      console.error('Assessment API error:', error)
      setApiError(
        error.message ||
          'Unable to connect to the backend. Check that the backend server is running.'
      )
    } finally {
      setLoading(false)
    }
  }

  const selectedSymptoms = symptoms.filter(
    (symptom) => formData[symptom] === 1
  )

  const restartAssessment = () => {
    setFormData(initialForm)
    setErrors({})
    setStep(1)
    setSubmitted(false)
    setLoading(false)
    setApiError('')
    setApiResult(null)
    setPatientLocation(null)
    setLocationMessage('')
    setPage('assessment')
  }

  const renderSelect = (name, label, options, placeholder) => (
    <div className="form-group">
      <label htmlFor={name}>{label} *</label>

      <select
        id={name}
        value={formData[name]}
        onChange={(e) => updateField(name, e.target.value)}
        className={errors[name] ? 'input-error' : ''}
      >
        <option value="">{placeholder}</option>
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>

      {errors[name] && (
        <span className="error-message">{errors[name]}</span>
      )}
    </div>
  )

  const renderRadioCards = (name, label, options) => (
    <div className="form-group">
      <label>{label} *</label>

      <div className="radio-grid">
        {options.map((option) => (
          <label
            key={option}
            className={`radio-card ${
              formData[name] === option ? 'selected' : ''
            }`}
          >
            <input
              type="radio"
              name={name}
              value={option}
              checked={formData[name] === option}
              onChange={(e) => updateField(name, e.target.value)}
            />
            <span>{option}</span>
          </label>
        ))}
      </div>

      {errors[name] && (
        <span className="error-message">{errors[name]}</span>
      )}
    </div>
  )

  const renderHome = () => (
    <>
      <section className="hero-section">
        <div className="hero-content">
          <span className="eyebrow">
            YOUR HEALTHCARE SUPPORT PARTNER
          </span>

          <h1>
            Find the healthcare support
            <span> that suits your needs.</span>
          </h1>

          <p>
            Navigate your cancer healthcare journey with personalized
            support and suitable healthcare facility recommendations.
          </p>

          <button className="primary-button" onClick={startAssessment}>
            Start Assessment →
          </button>

          <p className="disclaimer">
            This system supports healthcare navigation and does not
            provide a medical diagnosis.
          </p>
        </div>

        <div className="hero-visual">
          <div className="medical-circle">
            <div className="medical-icon">✚</div>
            <span className="circle-text">CarePath</span>
            <span className="circle-subtext">Healthcare Navigation</span>
          </div>
        </div>
      </section>

      <section className="features-section" id="about">
        <div className="section-heading">
          <span>HOW CAREPATH HELPS</span>
          <h2>Healthcare support, made simpler.</h2>
          <p>Guidance to help you navigate your healthcare needs.</p>
        </div>

        <div className="feature-grid">
          <div className="feature-card">
            <div className="feature-icon">♡</div>
            <h3>Guided Assessment</h3>
            <p>Share your healthcare information through a simple assessment.</p>
          </div>

          <div className="feature-card">
            <div className="feature-icon">⌕</div>
            <h3>Personalized Support</h3>
            <p>Organize your healthcare support requirements.</p>
          </div>

          <div className="feature-card">
            <div className="feature-icon">✚</div>
            <h3>Facility Recommendations</h3>
            <p>
              Find healthcare facilities based on your personalized support
              requirements.
            </p>
          </div>
        </div>
      </section>
    </>
  )

  const renderReview = () => (
    <div className="review-list">
      {[
        ['Patient Information', 1, [
          ['Age', `${formData.age_years} years`],
          ['City', formData.city],
        ]],
        ['Cancer Information', 2, [
          ['Cancer Type', formData.cancer_type],
          ['Cancer Stage', formData.cancer_stage],
        ]],
        ['Treatment Information', 3, [
          ['Current Treatment', formData.current_treatment],
        ]],
        ['Symptom Details', 4, [
          ['Severity', formData.symptom_severity],
          ['Duration', formData.symptom_duration],
          ['Frequency', formData.symptom_frequency],
        ]],
        ['Symptoms Checklist', 5, [
          ['Selected Symptoms', selectedSymptoms.join(', ') || 'None'],
        ]],
        ['Support Requirements', 6, [
          ['Caregiver Support', formData.needs_caregiver_support],
          ['Hospital Transport', formData.has_transport_to_hospital],
        ]],
      ].map(([heading, targetStep, fields]) => (
        <div className="review-section" key={heading}>
          <div className="review-heading">
            <h3>{heading}</h3>
            <button type="button" onClick={() => setStep(targetStep)}>
              Edit
            </button>
          </div>

          {fields.map(([label, value]) => (
            <p key={label}>
              <strong>{label}:</strong> {value}
            </p>
          ))}
        </div>
      ))}

      <p className="review-note">
        Please check your information before completing the assessment.
      </p>
    </div>
  )

  // Helper functions for displaying backend facility results.
  const getFacilityName = (facility) =>
    facility.facility_name || facility.name || 'Healthcare Facility'

  const getMatchedSupportServices = (facility) => {
    const services = facility.matched_support_services || []

    if (!Array.isArray(services)) return []

    return services
      .map((item) =>
        typeof item === 'string'
          ? item
          : item.service_name || item.service || item.name || ''
      )
      .filter(Boolean)
  }

  const getMatchPercentage = (facility) => {
    if (typeof facility.match_percentage === 'number') {
      return facility.match_percentage
    }

    if (
      typeof facility.match_count === 'number' &&
      typeof facility.required_count === 'number' &&
      facility.required_count > 0
    ) {
      return (facility.match_count / facility.required_count) * 100
    }

    return null
  }

  const renderFacilityCard = (facility, index, type) => {
    const matchedServices = getMatchedSupportServices(facility)
    const percentage = getMatchPercentage(facility)

    return (
      <div
        className="result-facility"
        key={facility.facility_id || index}
      >
        <h3>{getFacilityName(facility)}</h3>

        <p>
          <strong>City:</strong> {facility.city || 'Not available'}
        </p>

        <p>
          <strong>Address:</strong> {facility.address || 'Not available'}
        </p>

        {type === 'support' && (
          <>
            {matchedServices.length > 0 && (
              <div className="matched-services">
                <strong>Matched Support Services:</strong>
                <ul>
                  {matchedServices.map((service, i) => (
                    <li key={i}>{service}</li>
                  ))}
                </ul>
              </div>
            )}

            {percentage !== null && (
              <p>
                <strong>Match Percentage:</strong>{' '}
                {percentage.toFixed(2)}%
              </p>
            )}

            <p>
              <strong>Verification Status:</strong>{' '}
              {facility.verification_status ||
                'Verified mapping returned by backend'}
            </p>
          </>
        )}

        {typeof facility.distance_km === 'number' && (
          <p>
            <strong>Distance:</strong> {facility.distance_km.toFixed(2)} km
          </p>
        )}
      </div>
    )
  }

  const renderResults = () => {
    if (!apiResult) return null

    const supportResult =
      apiResult.support_facility_recommendations || {}

    const supportFacilities = Array.isArray(supportResult.results)
      ? supportResult.results
      : []

    const services = Array.isArray(apiResult.support_services)
      ? apiResult.support_services
      : []

    // Collect all support services matched by recommended facilities.
    const matchedServiceNames = new Set(
      supportFacilities
        .flatMap((facility) => getMatchedSupportServices(facility))
        .map((service) =>
          service.toLowerCase().replace(/[^a-z0-9]/g, '')
        )
    )

    const isServiceMatched = (serviceName) => {
      const normalizedName = serviceName
        .toLowerCase()
        .replace(/[^a-z0-9]/g, '')

      return matchedServiceNames.has(normalizedName)
    }

    return (
      <main className="assessment-page">
        <div className="assessment-container results-container">
          <div className="assessment-form">
            <div className="success-icon">✓</div>

            <h1>Assessment Completed!</h1>

            <p className="assessment-description">
              Your information has been processed successfully.
              Here are your personalized healthcare navigation results.
            </p>

            {/* PATIENT SUMMARY */}
            <div className="review-section">
              <h2>Patient Summary</h2>

              <p>
                <strong>Cancer Type:</strong>{' '}
                {apiResult.patient_summary?.cancer_type ||
                  formData.cancer_type}
              </p>

              <p>
                <strong>Current Treatment:</strong>{' '}
                {apiResult.patient_summary?.current_treatment ||
                  formData.current_treatment}
              </p>

              <p>
                <strong>City:</strong>{' '}
                {apiResult.patient_summary?.city || formData.city}
              </p>
            </div>

            {/* ML SUPPORT REQUIREMENT */}
            <div className="review-section">
              <h2>Healthcare Support Requirement</h2>

              <h3 className="support-level">
                {apiResult.support_requirement || 'Not available'}
              </h3>

              <p>
                {apiResult.coordination_guidance ||
                  'No coordination guidance was returned.'}
              </p>
            </div>

            {/* REQUIRED SUPPORT SERVICES */}
            <div className="review-section">
              <h2>Required Healthcare Support Services</h2>

              {services.length > 0 ? (
                services.map((item, index) => {
                  const originalServiceName =
                    item.service || 'Support service'

                  const normalizedName = originalServiceName
                    .toLowerCase()
                    .replace(/[^a-z0-9]/g, '')

                  const isGeneralGuidance = [
                    'generalsymptomsupportinformation',
                    'generalsymptomguidance',
                  ].includes(normalizedName)

                  const isNavigationOnly = [
                    'caregiversupport',
                    'transportationassistance',
                  ].includes(normalizedName)

                  const isInformational =
                    isGeneralGuidance || isNavigationOnly

                  const serviceName = isGeneralGuidance
                    ? 'General Symptom Guidance'
                    : originalServiceName

                  const matched = isServiceMatched(originalServiceName)

                  return (
                    <div className="result-service" key={index}>
                      <div className="service-heading">
                        <h3>{serviceName}</h3>

                        <span
                          className={`service-status ${
                            isInformational
                              ? 'guidance'
                              : matched
                                ? 'matched'
                                : 'unmatched'
                          }`}
                        >
                          {isGeneralGuidance
                            ? 'General guidance — no facility mapping required'
                            : isNavigationOnly
                              ? 'Navigation-only support — no facility mapping required'
                              : matched
                                ? '✓ Facility match found'
                                : 'No facility match'}
                        </span>
                      </div>

                      <p>{item.reason || ''}</p>

                      {!matched && !isInformational && (
                        <p className="unmatched-message">
                          This support requirement was identified, but no
                          corresponding facility mapping is currently available
                          in our database. Please contact a healthcare facility
                          directly to enquire about this service.
                        </p>
                      )}
                    </div>
                  )
                })
              ) : (
                <p>No additional support services were identified.</p>
              )}
            </div>

            {/* VERIFIED SUPPORT FACILITY MATCHES */}
            <div className="review-section">
              <h2>Recommended Healthcare Support Facilities</h2>

              <p className="review-note">
                Facilities displayed here have matching support-service
                mappings in the project database. Match percentage
                represents service coverage, not clinical quality.
              </p>

              {supportFacilities.length > 0 ? (
                supportFacilities.map((facility, index) =>
                  renderFacilityCard(facility, index, 'support')
                )
              ) : (
                <p>
                  {supportResult.message ||
                    'No verified support-facility matches were found for the required services in this city.'}
                </p>
              )}
            </div>

            {/* DISCLAIMER */}
            <div className="review-section">
              <h2>Important Information</h2>

              <p>
                {apiResult.disclaimer ||
                  'These are healthcare navigation suggestions, not medical diagnoses or emergency triage decisions.'}
              </p>
            </div>

            <div className="result-actions">
              <button
                className="primary-button"
                onClick={restartAssessment}
              >
                Start Again
              </button>

              <button className="back-button" onClick={goHome}>
                Back to Home
              </button>
            </div>
          </div>
        </div>
      </main>
    )
  }

  const renderAssessmentStep = () => {
    switch (step) {
      case 1:
        return (
          <div className="assessment-form">
            <h2>Patient Information</h2>

            <p className="form-description">
              Let's start with some basic information.
            </p>

            <div className="form-group">
              <label htmlFor="age_years">Age (in years) *</label>

              <input
                id="age_years"
                type="number"
                min="1"
                max="120"
                placeholder="Enter your age"
                value={formData.age_years}
                onChange={(e) => updateField('age_years', e.target.value)}
                className={errors.age_years ? 'input-error' : ''}
              />

              {errors.age_years && (
                <span className="error-message">{errors.age_years}</span>
              )}
            </div>

            <div className="form-group">
              <label htmlFor="city">City *</label>

              <input
                id="city"
                type="text"
                minLength="2"
                maxLength="100"
                placeholder="Enter your city"
                value={formData.city}
                onChange={(e) => updateField('city', e.target.value)}
                className={errors.city ? 'input-error' : ''}
              />

              {errors.city && (
                <span className="error-message">{errors.city}</span>
              )}
            </div>

            <div className="form-group location-group">
              <label>Current Location (Optional)</label>

              <button
                type="button"
                className="back-button"
                onClick={getCurrentLocation}
                disabled={locationLoading}
              >
                {locationLoading
                  ? 'Getting Location...'
                  : patientLocation
                    ? '✓ Location Captured'
                    : '📍 Use My Current Location'}
              </button>

              {locationMessage && (
                <p className="location-message">{locationMessage}</p>
              )}

              <p className="form-description">
                Share your location to calculate the distance between you
                and recommended healthcare facilities. You can continue
                without sharing your location.
              </p>
            </div>
          </div>
        )

      case 2:
        return (
          <div className="assessment-form">
            <h2>Cancer Information</h2>

            <p className="form-description">
              Please provide the cancer-related information.
            </p>

            {renderSelect(
              'cancer_type',
              'Cancer Type',
              ['Breast Cancer', 'Lung Cancer'],
              'Select cancer type'
            )}

            {renderSelect(
              'cancer_stage',
              'Cancer Stage',
              ['Not sure', 'Stage I', 'Stage II', 'Stage III', 'Stage IV'],
              'Select cancer stage'
            )}
          </div>
        )

      case 3:
        return (
          <div className="assessment-form">
            <h2>Treatment Information</h2>

            <p className="form-description">
              Select the treatment that applies to you.
            </p>

            {renderSelect(
              'current_treatment',
              'Current Treatment',
              treatments,
              'Select current treatment'
            )}
          </div>
        )

      case 4:
        return (
          <div className="assessment-form">
            <h2>Symptom Details</h2>

            <p className="form-description">
              Tell us about the severity, duration and frequency of symptoms.
            </p>

            {renderSelect(
              'symptom_severity',
              'Symptom Severity',
              ['Mild', 'Moderate', 'Severe'],
              'Select severity'
            )}

            {renderSelect(
              'symptom_duration',
              'Symptom Duration',
              [
                '1-3 months',
                '1-4 weeks',
                '3-6 months',
                'Less than 1 week',
                'More than 6 months',
                'Not applicable',
              ],
              'Select duration'
            )}

            {renderSelect(
              'symptom_frequency',
              'Symptom Frequency',
              [
                'Constant',
                'Daily',
                'Not applicable',
                'Occasionally',
                'Several times a week',
              ],
              'Select frequency'
            )}
          </div>
        )

      case 5:
        return (
          <div className="assessment-form">
            <h2>Symptoms Checklist</h2>

            <p className="form-description">
              Select all symptoms that are currently present. Leave
              unselected if none apply.
            </p>

            <div className="symptom-grid">
              {symptoms.map((symptom) => (
                <label
                  key={symptom}
                  className={`symptom-option ${
                    formData[symptom] === 1 ? 'selected' : ''
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={formData[symptom] === 1}
                    onChange={(e) =>
                      updateField(symptom, e.target.checked ? 1 : 0)
                    }
                  />

                  <span>{symptom}</span>
                </label>
              ))}
            </div>

            <p className="selection-count">
              {selectedSymptoms.length} of 26 symptoms selected
            </p>
          </div>
        )

      case 6:
        return (
          <div className="assessment-form">
            <h2>Support Requirements</h2>

            <p className="form-description">
              Tell us about the additional support you may need.
            </p>

            {renderRadioCards(
              'needs_caregiver_support',
              'Do you need caregiver support?',
              ['No', 'Sometimes', 'Yes']
            )}

            {renderRadioCards(
              'has_transport_to_hospital',
              'Do you have transport to the hospital?',
              ['No', 'Sometimes', 'Yes']
            )}
          </div>
        )

      case 7:
        return (
          <div className="assessment-form">
            <h2>Review Your Information</h2>

            <p className="form-description">
              Please review all the information before submitting.
            </p>

            {renderReview()}
          </div>
        )

      default:
        return null
    }
  }

  return (
    <div className="app">
      <header className="navbar">
        <div className="logo" onClick={goHome}>
          <span className="logo-icon">✚</span>
          <span>CarePath</span>
        </div>

        <nav>
          <button className="nav-link" onClick={goHome}>
            Home
          </button>

          <button
            className="nav-link"
            onClick={() => {
              setPage('home')
              setTimeout(() => {
                document.getElementById('about')?.scrollIntoView({
                  behavior: 'smooth',
                })
              }, 0)
            }}
          >
            About
          </button>

          <button className="nav-button" onClick={startAssessment}>
            Get Started
          </button>
        </nav>
      </header>

      {page === 'home' && renderHome()}

      {page === 'assessment' && (
        <main className="assessment-page">
          <div className="assessment-container">
            {submitted ? (
              renderResults()
            ) : (
              <>
                <span className="eyebrow">CAREPATH ASSESSMENT</span>

                <h1>Patient Assessment</h1>

                <p className="assessment-description">
                  Please provide your information to help us understand
                  your healthcare support requirements.
                </p>

                <div className="progress-info">
                  <span>Step {step} of 7</span>
                  <span>{steps[step - 1]}</span>
                </div>

                <div
                  className="progress-bar"
                  role="progressbar"
                  aria-valuenow={step}
                  aria-valuemin="1"
                  aria-valuemax="7"
                >
                  <div
                    className="progress-fill"
                    style={{ width: `${(step / 7) * 100}%` }}
                  />
                </div>

                <form
                  onSubmit={
                    step === 7
                      ? handleSubmit
                      : (event) => {
                          event.preventDefault()
                          nextStep()
                        }
                  }
                >
                  {renderAssessmentStep()}

                  {apiError && (
                    <div className="error-message api-error">
                      <strong>Submission failed:</strong> {apiError}

                      <p>
                        Please check that your backend server is running
                        and try again.
                      </p>
                    </div>
                  )}

                  <div className="form-buttons">
                    {step > 1 ? (
                      <button
                        type="button"
                        className="back-button"
                        onClick={previousStep}
                        disabled={loading}
                      >
                        ← Previous
                      </button>
                    ) : (
                      <button
                        type="button"
                        className="back-button"
                        onClick={goHome}
                        disabled={loading}
                      >
                        ← Back to Home
                      </button>
                    )}

                    {step < 7 ? (
                      <button type="submit" className="primary-button">
                        Next →
                      </button>
                    ) : (
                      <button
                        type="submit"
                        className="primary-button"
                        disabled={loading}
                      >
                        {loading
                          ? 'Processing Assessment...'
                          : 'Complete Assessment ✓'}
                      </button>
                    )}
                  </div>
                </form>
              </>
            )}
          </div>
        </main>
      )}

      <footer className="footer">
        <p>© 2026 CarePath | Healthcare Navigation System</p>
        <p>Supporting your healthcare journey.</p>
      </footer>
    </div>
  )
}

export default App