/**
 * CivicLens AI — Registration Page (v5 — Cinematic Pitch Mode)
 */

import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { useAuth } from '../hooks/useAuth';
import { Shield, Mail, Lock, User, MapPin, ArrowRight, AlertCircle } from 'lucide-react';

const USER_TYPES = [
  { value: 'student', label: '🎓 Student', desc: 'Scholarships, education schemes' },
  { value: 'msme', label: '🏭 MSME', desc: 'Business loans, trade support' },
  { value: 'startup', label: '🚀 Startup Founder', desc: 'Funding, incubation schemes' },
  { value: 'farmer', label: '🌾 Farmer', desc: 'Agriculture, rural development' },
  { value: 'ngo', label: '🤝 NGO', desc: 'Welfare, social development' },
  { value: 'citizen', label: '🇮🇳 Citizen', desc: 'All government schemes' },
];

const STATES = [
  'All India', 'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar',
  'Chhattisgarh', 'Delhi', 'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh',
  'Jharkhand', 'Karnataka', 'Kerala', 'Madhya Pradesh', 'Maharashtra',
  'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland', 'Odisha', 'Punjab',
  'Rajasthan', 'Sikkim', 'Tamil Nadu', 'Telangana', 'Tripura',
  'Uttar Pradesh', 'Uttarakhand', 'West Bengal',
];

const EDUCATION_LEVELS = [
  'School',
  'Diploma',
  'Undergraduate',
  'Postgraduate',
  'Doctoral',
  'Not Applicable',
];

const INCOME_BRACKETS = [
  { value: 'below_2_lakh', label: 'Below 2 Lakh per year' },
  { value: '2_to_5_lakh', label: '2 to 5 Lakh per year' },
  { value: '5_to_10_lakh', label: '5 to 10 Lakh per year' },
  { value: 'above_10_lakh', label: 'Above 10 Lakh per year' },
];

const INTEREST_OPTIONS = [
  'Scholarships', 'Education', 'Healthcare', 'Agriculture', 'Startup',
  'Business', 'Jobs', 'Technology', 'Housing', 'Welfare',
];

const CHALLENGE_OPTIONS = [
  'Funding', 'Awareness', 'Documents', 'Deadlines', 'Health Costs', 'Market Access', 'Skills',
];

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    user_type: 'citizen',
    state: 'All India',
    district: '',
    occupation: '',
    education_level: 'Not Applicable',
    income_bracket: '2_to_5_lakh',
    is_first_time_applicant: true,
    needs_disability_support: false,
    interests: [],
    challenges: [],
  });
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const toggleArrayOption = (field, value) => {
    setForm((prev) => {
      const exists = prev[field].includes(value);
      return {
        ...prev,
        [field]: exists ? prev[field].filter((v) => v !== value) : [...prev[field], value],
      };
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (form.password.length < 6) {
      setError('Password must be at least 6 characters.');
      return;
    }
    if (form.password !== confirmPassword) {
      setError('Password and confirm password do not match.');
      return;
    }
    if (form.interests.length === 0) {
      setError('Select at least one interest so we can personalize schemes for you.');
      return;
    }

    setLoading(true);
    try {
      await register(form);
      navigate('/app');
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-navy-700 noise-bg flex items-center justify-center px-4 py-8 relative overflow-hidden">
      <div className="animated-bg"><div className="animated-bg-orb3" /></div>
      <div className="fixed inset-0 grid-pattern pointer-events-none z-[1]" />
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
        className="w-full max-w-lg relative z-10"
      >
        {/* Logo */}
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center gap-3">
            <motion.div
              whileHover={{ scale: 1.08, rotate: 3 }}
              whileTap={{ scale: 0.95 }}
              className="w-12 h-12 rounded-xl saffron-gradient flex items-center justify-center shadow-lg shadow-saffron-500/25 ring-2 ring-saffron-500/10"
            >
              <Shield className="w-6 h-6 text-white" />
            </motion.div>
            <span className="font-display font-bold text-2xl text-white tracking-tight">
              CivicLens <span className="text-gradient-hero">AI</span>
            </span>
          </Link>
          <p className="text-gray-400 mt-3 text-sm">Create your civic intelligence profile</p>
        </div>

        <div className="glass-card-cinematic p-8">
          <form onSubmit={handleSubmit} className="space-y-5">
            <AnimatePresence>
              {error && (
                <motion.div
                  initial={{ opacity: 0, y: -8, height: 0 }}
                  animate={{ opacity: 1, y: 0, height: 'auto' }}
                  exit={{ opacity: 0, y: -8, height: 0 }}
                  className="flex items-center gap-2 p-3 rounded-xl bg-red-500/[0.08] border border-red-500/15 text-red-400 text-sm"
                >
                  <AlertCircle className="w-4 h-4 flex-shrink-0" />
                  {error}
                </motion.div>
              )}
            </AnimatePresence>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-1.5">Full Name</label>
              <div className="relative">
                <User className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                <input name="full_name" value={form.full_name} onChange={handleChange}
                  className="input-field pl-11" placeholder="Your full name" required />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-1.5">Email</label>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                <input name="email" type="email" value={form.email} onChange={handleChange}
                  className="input-field pl-11" placeholder="you@example.com" required />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-1.5">Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                <input name="password" type="password" value={form.password} onChange={handleChange}
                  className="input-field pl-11" placeholder="Minimum 6 characters" required minLength={6} />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-1.5">Confirm Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                <input
                  type="password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  className="input-field pl-11"
                  placeholder="Re-enter your password"
                  required
                />
              </div>
            </div>

            {/* User Type Selection */}
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">I am a...</label>
              <div className="grid grid-cols-2 gap-2">
                {USER_TYPES.map((type) => (
                  <motion.button
                    key={type.value}
                    type="button"
                    whileHover={{ scale: 1.03, y: -2 }}
                    whileTap={{ scale: 0.97 }}
                    onClick={() => setForm({ ...form, user_type: type.value })}
                    className={`p-3 rounded-xl text-left transition-colors border ${
                      form.user_type === type.value
                        ? 'bg-saffron-500/15 border-saffron-500/30 text-white shadow-sm shadow-saffron-500/10'
                        : 'bg-white/5 border-white/10 text-gray-400 hover:bg-white/10'
                    }`}
                  >
                    <p className="text-sm font-medium">{type.label}</p>
                    <p className="text-xs text-gray-500 mt-0.5">{type.desc}</p>
                  </motion.button>
                ))}
              </div>
            </div>

            {/* State */}
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-1.5">State</label>
              <div className="relative">
                <MapPin className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                <select name="state" value={form.state} onChange={handleChange}
                  className="input-field pl-11 appearance-none">
                  {STATES.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-1.5">District (Optional)</label>
              <input
                name="district"
                value={form.district}
                onChange={handleChange}
                className="input-field"
                placeholder="e.g., Pune"
              />
            </div>

            <div className="border border-white/[0.08] rounded-xl p-4 bg-white/[0.02] space-y-4">
              <h3 className="text-sm font-semibold text-white">First-time profile questions</h3>
              <p className="text-xs text-gray-400">These answers help CivicLens rank schemes for your exact needs.</p>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-gray-400 mb-1">Occupation</label>
                  <input
                    name="occupation"
                    value={form.occupation}
                    onChange={handleChange}
                    className="input-field text-sm"
                    placeholder="e.g., Undergraduate student"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-400 mb-1">Education Level</label>
                  <select
                    name="education_level"
                    value={form.education_level}
                    onChange={handleChange}
                    className="input-field text-sm"
                  >
                    {EDUCATION_LEVELS.map((level) => (
                      <option key={level} value={level}>{level}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs text-gray-400 mb-1">Annual Household Income</label>
                <select
                  name="income_bracket"
                  value={form.income_bracket}
                  onChange={handleChange}
                  className="input-field text-sm"
                >
                  {INCOME_BRACKETS.map((opt) => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs text-gray-400 mb-2">Your top interests (pick at least one)</label>
                <div className="flex flex-wrap gap-2">
                  {INTEREST_OPTIONS.map((interest) => {
                    const selected = form.interests.includes(interest);
                    return (
                      <button
                        type="button"
                        key={interest}
                        onClick={() => toggleArrayOption('interests', interest)}
                        className={`px-3 py-1.5 rounded-lg text-xs border transition-colors ${
                          selected
                            ? 'bg-saffron-500/15 border-saffron-500/35 text-saffron-300'
                            : 'bg-white/[0.02] border-white/[0.1] text-gray-400 hover:bg-white/[0.06]'
                        }`}
                      >
                        {interest}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <label className="block text-xs text-gray-400 mb-2">Main difficulties you face</label>
                <div className="flex flex-wrap gap-2">
                  {CHALLENGE_OPTIONS.map((challenge) => {
                    const selected = form.challenges.includes(challenge);
                    return (
                      <button
                        type="button"
                        key={challenge}
                        onClick={() => toggleArrayOption('challenges', challenge)}
                        className={`px-3 py-1.5 rounded-lg text-xs border transition-colors ${
                          selected
                            ? 'bg-blue-500/15 border-blue-500/35 text-blue-300'
                            : 'bg-white/[0.02] border-white/[0.1] text-gray-400 hover:bg-white/[0.06]'
                        }`}
                      >
                        {challenge}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
                <label className="flex items-center gap-2 text-gray-300">
                  <input
                    type="checkbox"
                    checked={form.is_first_time_applicant}
                    onChange={(e) => setForm({ ...form, is_first_time_applicant: e.target.checked })}
                  />
                  First-time scheme applicant
                </label>
                <label className="flex items-center gap-2 text-gray-300">
                  <input
                    type="checkbox"
                    checked={form.needs_disability_support}
                    onChange={(e) => setForm({ ...form, needs_disability_support: e.target.checked })}
                  />
                  Need disability support schemes
                </label>
              </div>
            </div>

            <button type="submit" disabled={loading}
              className="btn-primary w-full flex items-center justify-center gap-2">
              {loading ? (
                <div className="animate-spin rounded-full h-5 w-5 border-t-2 border-b-2 border-white"></div>
              ) : (
                <>Create Account <ArrowRight className="w-4 h-4" /></>
              )}
            </button>
          </form>
        </div>

        <p className="text-center text-sm text-gray-500 mt-6">
          Already have an account?{' '}
          <Link to="/login" className="text-saffron-400 hover:text-saffron-300 font-medium">Sign in</Link>
        </p>
      </motion.div>
    </div>
  );
}
