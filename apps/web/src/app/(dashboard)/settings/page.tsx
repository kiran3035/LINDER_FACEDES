'use client';

import { useEffect, useState } from 'react';
import TopBar from '@/components/layout/TopBar';
import api from '@/lib/api';
import type { InterestProfile } from '@/types';

export default function SettingsPage() {
  const [profile, setProfile] = useState<InterestProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.getProfile().then(setProfile).finally(() => setLoading(false));
  }, []);

  async function handleSave() {
    if (!profile) return;
    setSaving(true);
    try {
      await api.updateProfile(profile as unknown as Record<string, unknown>);
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (err) {
      console.error(err);
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <div className="p-6"><div className="card p-6 animate-pulse h-64 bg-gray-50" /></div>;
  }

  return (
    <div>
      <TopBar
        title="Interest Profile Settings"
        subtitle="Configure what opportunities Lindner Facades is interested in"
        action={
          <button onClick={handleSave} disabled={saving} className="btn-primary">
            {saving ? 'Saving...' : saved ? 'Saved!' : 'Save Profile'}
          </button>
        }
      />

      <div className="p-6 max-w-3xl space-y-6">
        {saved && (
          <div className="bg-green-50 border border-green-200 rounded-lg p-3 text-sm text-green-700">
            Profile saved successfully.
          </div>
        )}

        {/* Primary Keywords */}
        <div className="card p-6">
          <h3 className="font-semibold text-gray-900 mb-4">Primary Keywords (High Weight)</h3>
          <p className="text-sm text-gray-500 mb-3">
            Keywords directly related to facade and curtain wall work. Comma-separated.
          </p>
          <textarea
            className="input-field font-mono text-xs"
            rows={4}
            value={profile?.primary_keywords?.keywords?.join(', ') || ''}
            onChange={(e) => setProfile((p) => p ? {
              ...p,
              primary_keywords: {
                ...p.primary_keywords,
                keywords: e.target.value.split(',').map((k) => k.trim()).filter(Boolean),
              }
            } : p)}
          />
        </div>

        {/* Secondary Keywords */}
        <div className="card p-6">
          <h3 className="font-semibold text-gray-900 mb-4">Secondary Keywords</h3>
          <textarea
            className="input-field font-mono text-xs"
            rows={3}
            value={profile?.secondary_keywords?.keywords?.join(', ') || ''}
            onChange={(e) => setProfile((p) => p ? {
              ...p,
              secondary_keywords: {
                ...p.secondary_keywords,
                keywords: e.target.value.split(',').map((k) => k.trim()).filter(Boolean),
              }
            } : p)}
          />
        </div>

        {/* Exclusion Keywords */}
        <div className="card p-6">
          <h3 className="font-semibold text-gray-900 mb-4">Exclusion Keywords</h3>
          <p className="text-sm text-gray-500 mb-3">
            Opportunities matching these keywords will be automatically excluded.
          </p>
          <textarea
            className="input-field font-mono text-xs"
            rows={2}
            value={profile?.exclusion_keywords?.join(', ') || ''}
            onChange={(e) => setProfile((p) => p ? {
              ...p,
              exclusion_keywords: e.target.value.split(',').map((k) => k.trim()).filter(Boolean),
            } : p)}
          />
        </div>

        {/* Value Thresholds */}
        <div className="card p-6">
          <h3 className="font-semibold text-gray-900 mb-4">Project Value Thresholds</h3>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Minimum Value (USD)</label>
              <input
                type="number"
                className="input-field"
                value={profile?.min_project_value || ''}
                onChange={(e) => setProfile((p) => p ? {
                  ...p, min_project_value: Number(e.target.value)
                } : p)}
              />
            </div>
            <div>
              <label className="label">Maximum Value (USD, 0 = unlimited)</label>
              <input
                type="number"
                className="input-field"
                value={profile?.max_project_value || ''}
                onChange={(e) => setProfile((p) => p ? {
                  ...p, max_project_value: Number(e.target.value) || undefined
                } : p)}
              />
            </div>
          </div>
        </div>

        {/* Target States */}
        <div className="card p-6">
          <h3 className="font-semibold text-gray-900 mb-4">Target States</h3>
          <p className="text-sm text-gray-500 mb-3">
            Two-letter state codes, comma-separated. Leave empty for all states.
          </p>
          <textarea
            className="input-field font-mono text-xs"
            rows={2}
            value={profile?.geography?.include_states?.join(', ') || ''}
            onChange={(e) => setProfile((p) => p ? {
              ...p,
              geography: {
                ...p.geography,
                include_states: e.target.value.split(',').map((s) => s.trim().toUpperCase()).filter(Boolean),
              }
            } : p)}
          />
        </div>
      </div>
    </div>
  );
}
