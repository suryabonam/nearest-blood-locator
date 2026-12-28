import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import './Register.css';

const API_URL = "https://nearest-blood-locator.onrender.com/api";
const BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"];

export default function Register() {
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    userType: 'donor',
    username: '',
    email: '',
    phone: '',
    city: '',
    bloodGroup: '',
    password: '',
    confirmPassword: '',
    latitude: null,
    longitude: null
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [validationErrors, setValidationErrors] = useState({});

  useEffect(() => {
    detectLocation();
  }, []);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
    if (validationErrors[name]) {
      setValidationErrors(prev => ({ ...prev, [name]: null }));
    }
    if (error) setError('');
  };

  const validate = () => {
    const errors = {};
    if (!formData.username.trim()) errors.username = "Username is required";
    if (!formData.email.trim()) errors.email = "Email is required";
    if (!formData.phone.trim()) errors.phone = "Phone number is required";
    if (!formData.city.trim()) errors.city = "Location is required";
    if ((formData.userType !== 'bank') && !formData.bloodGroup)
      errors.bloodGroup = "Blood group is required";
    if (!formData.password) errors.password = "Password is required";
    if (formData.password !== formData.confirmPassword)
      errors.confirmPassword = "Passwords do not match";

    setValidationErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const detectLocation = () => {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(async ({ coords }) => {
      const { latitude, longitude } = coords;
      try {
        const res = await fetch(
          `https://nominatim.openstreetmap.org/reverse?lat=${latitude}&lon=${longitude}&format=json`
        );
        const data = await res.json();
        const city =
          data.address.city ||
          data.address.town ||
          data.address.village ||
          data.address.county ||
          '';
        setFormData(prev => ({ ...prev, city, latitude, longitude }));
      } catch {
        setFormData(prev => ({ ...prev, latitude, longitude }));
      }
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;

    setLoading(true);
    try {
      const payload = {
        username: formData.username.trim(),
        email: formData.email.trim(),
        phone: formData.phone.trim(),
        city: formData.city.trim(),
        password: formData.password,
        userType: formData.userType,
        latitude: formData.latitude,
        longitude: formData.longitude,
        ...(formData.userType !== 'bank' && { bloodGroup: formData.bloodGroup })
      };

      const res = await fetch(`${API_URL}/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.msg || "Registration failed");

      alert("Registration successful! Please login.");
      navigate('/login');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="register-page">
      <div className="register-card">
        <div className="register-header">
          <h2>🩸 Create Account</h2>
          <p>Join the Nearest Blood Locator network</p>
        </div>

        {error && <div className="error-banner">{error}</div>}

        <form className="register-form" onSubmit={handleSubmit}>

          <div className="form-group full-width">
            <label>Register As</label>
            <select name="userType" value={formData.userType} onChange={handleChange}>
              <option value="donor">Blood Donor</option>
              <option value="recipient">Recipient</option>
              <option value="bank">Blood Bank</option>
            </select>
          </div>

          <div className="form-group">
            <label>{formData.userType === 'bank' ? 'Blood Bank Name' : 'Username'}</label>
            <input name="username" value={formData.username} onChange={handleChange} />
            {validationErrors.username && <span className="error-text">{validationErrors.username}</span>}
          </div>

          <div className="form-group">
            <label>Email</label>
            <input name="email" value={formData.email} onChange={handleChange} />
            {validationErrors.email && <span className="error-text">{validationErrors.email}</span>}
          </div>

          <div className="form-group">
            <label>Phone Number</label>
            <input name="phone" value={formData.phone} onChange={handleChange} />
            {validationErrors.phone && <span className="error-text">{validationErrors.phone}</span>}
          </div>

          <div className="form-group full-width">
            <label>City / Location</label>
            <div className="location-row">
              <input name="city" value={formData.city} onChange={handleChange} />
              <button type="button" className="detect-btn" onClick={detectLocation}>📍 Detect</button>
            </div>
            {validationErrors.city && <span className="error-text">{validationErrors.city}</span>}
          </div>

          {(formData.userType !== 'bank') && (
            <div className="form-group full-width fade-in">
              <label>Blood Group</label>
              <select name="bloodGroup" value={formData.bloodGroup} onChange={handleChange}>
                <option value="">Select</option>
                {BLOOD_GROUPS.map(bg => <option key={bg}>{bg}</option>)}
              </select>
              {validationErrors.bloodGroup && <span className="error-text">{validationErrors.bloodGroup}</span>}
            </div>
          )}

          <div className="form-group">
            <label>Password</label>
            <input type="password" name="password" value={formData.password} onChange={handleChange} />
          </div>

          <div className="form-group">
            <label>Confirm Password</label>
            <input type="password" name="confirmPassword" value={formData.confirmPassword} onChange={handleChange} />
          </div>

          <div className="form-actions">
            <button className="btn-register" disabled={loading}>
              {loading ? "Creating Account..." : "Register"}
            </button>
          </div>

          <p className="login-link">
            Already have an account? <Link to="/login">Login here</Link>
          </p>
        </form>
      </div>
    </div>
  );
}
