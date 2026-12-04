import React, { useMemo, useState } from 'react';
import { MapPin, ZoomIn, ZoomOut, RotateCcw } from 'lucide-react';
import { formatINRCompact } from '../api/client';
import { Company, SimulationRecord } from '../types';

interface CompanyMapProps {
  company: Company | null;
  simulation: SimulationRecord | null;
}

interface GeoPoint {
  x: number; // 0..400 SVG space across India
  y: number; // 0..420
  lat: string;
  lon: string;
  region: string;
}

const INDIA_CITIES: Record<string, GeoPoint> = {
  bengaluru: { x: 162, y: 318, lat: '12.97° N', lon: '77.59° E', region: 'South India Tech & F&B Hub' },
  bangalore: { x: 162, y: 318, lat: '12.97° N', lon: '77.59° E', region: 'South India Tech & F&B Hub' },
  indiranagar: { x: 164, y: 317, lat: '12.97° N', lon: '77.64° E', region: 'Bengaluru Metro Zone' },
  mumbai: { x: 108, y: 245, lat: '19.07° N', lon: '72.87° E', region: 'Western Financial Corridor' },
  pune: { x: 122, y: 254, lat: '18.52° N', lon: '73.85° E', region: 'Western Manufacturing & SaaS Belt' },
  delhi: { x: 158, y: 112, lat: '28.61° N', lon: '77.20° E', region: 'NCR Northern Hub' },
  ncr: { x: 160, y: 114, lat: '28.55° N', lon: '77.25° E', region: 'NCR Northern Hub' },
  gurugram: { x: 154, y: 116, lat: '28.45° N', lon: '77.02° E', region: 'NCR Corporate Zone' },
  noida: { x: 164, y: 114, lat: '28.53° N', lon: '77.39° E', region: 'NCR Tech Corridor' },
  hyderabad: { x: 175, y: 268, lat: '17.38° N', lon: '78.48° E', region: 'Deccan Commerce Cluster' },
  chennai: { x: 194, y: 316, lat: '13.08° N', lon: '80.27° E', region: 'Coromandel Industrial Coast' },
  kolkata: { x: 282, y: 204, lat: '22.57° N', lon: '88.36° E', region: 'Eastern Metro Market' },
  ahmedabad: { x: 102, y: 194, lat: '23.02° N', lon: '72.57° E', region: 'Gujarat Enterprise Belt' },
  jaipur: { x: 138, y: 144, lat: '26.91° N', lon: '75.78° E', region: 'Rajasthan Commercial Hub' },
  kochi: { x: 146, y: 356, lat: '9.93° N', lon: '76.26° E', region: 'Kerala Coastal Market' },
  chandigarh: { x: 152, y: 84, lat: '30.73° N', lon: '76.77° E', region: 'North-West Growth Hub' },
  lucknow: { x: 204, y: 142, lat: '26.84° N', lon: '80.94° E', region: 'UP Urban Market' },
  indore: { x: 146, y: 202, lat: '22.71° N', lon: '75.85° E', region: 'Central India Commercial Hub' },
  surat: { x: 106, y: 214, lat: '21.17° N', lon: '72.83° E', region: 'South Gujarat Trade Hub' },
};

function resolveGeo(locationText: string | null | undefined): GeoPoint {
  const low = (locationText || '').toLowerCase();
  for (const [key, pt] of Object.entries(INDIA_CITIES)) {
    if (low.includes(key)) return pt;
  }
  return { x: 168, y: 222, lat: '21.14° N', lon: '79.08° E', region: 'India Operating Footprint' };
}

export const CompanyMap: React.FC<CompanyMapProps> = ({ company, simulation }) => {
  const [zoom, setZoom] = useState(1);

  const geo = useMemo(() => resolveGeo(company?.location), [company?.location]);
  const viability = simulation?.viability ?? company?.latest_viability ?? null;
  const riskClass = simulation?.results?.scoring?.risk_classification;

  const markerColor =
    viability === null
      ? '#2563EB'
      : viability >= 70
      ? '#16A34A'
      : viability >= 40
      ? '#EAB308'
      : '#DC2626';

  return (
    <div className="vm-card overflow-hidden">
      <div className="px-5 py-3.5 border-b border-[#DBE7F5] flex flex-wrap items-center justify-between gap-3 bg-white">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-xl bg-[#2563EB]/10 flex items-center justify-center text-[#2563EB]">
            <MapPin className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-[#0F172A]">
              Company Market & Operating Footprint Map
            </h2>
            <p className="text-xs text-[#64748B]">
              Saved Location: <span className="font-medium text-[#0F172A]">{company?.location || 'India (Location not set)'}</span> · {geo.region} ({geo.lat}, {geo.lon})
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setZoom((z) => Math.min(2, +(z + 0.25).toFixed(2)))}
            className="p-1.5 rounded-lg border border-[#DBE7F5] hover:bg-[#F5F8FD]"
            title="Zoom in"
          >
            <ZoomIn className="w-4 h-4 text-[#0F172A]" />
          </button>
          <button
            type="button"
            onClick={() => setZoom((z) => Math.max(1, +(z - 0.25).toFixed(2)))}
            className="p-1.5 rounded-lg border border-[#DBE7F5] hover:bg-[#F5F8FD]"
            title="Zoom out"
          >
            <ZoomOut className="w-4 h-4 text-[#0F172A]" />
          </button>
          <button
            type="button"
            onClick={() => setZoom(1)}
            className="p-1.5 rounded-lg border border-[#DBE7F5] hover:bg-[#F5F8FD]"
            title="Reset view"
          >
            <RotateCcw className="w-4 h-4 text-[#0F172A]" />
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 bg-[#F5F8FD]">
        {/* Interactive India Geo Map */}
        <div className="lg:col-span-2 relative h-72 overflow-hidden flex items-center justify-center bg-gradient-to-br from-[#EEF4FC] to-[#E2ECF9]">
          <svg
            viewBox="0 0 400 410"
            className="w-full h-full max-h-72 transition-transform duration-200"
            style={{
              transform: `scale(${zoom})`,
              transformOrigin: `${(geo.x / 400) * 100}% ${(geo.y / 410) * 100}%`,
            }}
          >
            {/* Subtle Latitude/Longitude Grid */}
            {[80, 160, 240, 320].map((pos) => (
              <g key={pos}>
                <line x1="0" y1={pos} x2="400" y2={pos} stroke="#CBD5E1" strokeWidth="0.6" strokeDasharray="3 3" />
                <line x1={pos} y1="0" x2={pos} y2="410" stroke="#CBD5E1" strokeWidth="0.6" strokeDasharray="3 3" />
              </g>
            ))}

            {/* Clean Stylised India Silhouette */}
            <path
              d="M148,28 L178,24 L196,42 L188,68 L216,96 L248,118 L286,136 L332,126 L354,148 L334,174 L306,178 L292,208 L266,226 L236,256 L210,296 L194,334 L170,382 L152,384 L138,342 L114,284 L96,232 L78,196 L102,172 L96,144 L120,108 L136,72 Z"
              fill="#FFFFFF"
              stroke="#94A3B8"
              strokeWidth="1.6"
              strokeLinejoin="round"
            />

            {/* Reference Metro Nodes (subtle context) */}
            {(['delhi', 'mumbai', 'bengaluru', 'hyderabad', 'chennai', 'kolkata'] as const).map((city) => {
              const pt = INDIA_CITIES[city];
              return (
                <g key={city}>
                  <circle cx={pt.x} cy={pt.y} r="2.5" fill="#94A3B8" />
                  <text x={pt.x + 5} y={pt.y + 3} fontSize="8" fill="#64748B" className="capitalize">
                    {city}
                  </text>
                </g>
              );
            })}

            {/* Active Company Operating Radius */}
            <circle cx={geo.x} cy={geo.y} r="24" fill={markerColor} fillOpacity="0.14" stroke={markerColor} strokeWidth="1" strokeDasharray="3 2" />
            <circle cx={geo.x} cy={geo.y} r="10" fill={markerColor} fillOpacity="0.28" />

            {/* Company Location Pin */}
            <circle cx={geo.x} cy={geo.y} r="5.5" fill={markerColor} stroke="#FFFFFF" strokeWidth="2" />
            <rect
              x={Math.min(265, Math.max(12, geo.x + 10))}
              y={Math.max(14, geo.y - 22)}
              width="120"
              height="30"
              rx="6"
              fill="#0B1F3A"
            />
            <text
              x={Math.min(265, Math.max(12, geo.x + 10)) + 8}
              y={Math.max(14, geo.y - 22) + 12}
              fontSize="8.5"
              fontWeight="600"
              fill="#FFFFFF"
            >
              {(company?.name || 'Company').slice(0, 18)}
            </text>
            <text
              x={Math.min(265, Math.max(12, geo.x + 10)) + 8}
              y={Math.max(14, geo.y - 22) + 23}
              fontSize="7.5"
              fill="#CBD5E1"
            >
              {company?.company_state === 'launched' ? 'Launched' : 'Pre-launch'} · {company?.industry || 'Startup'}
            </text>
          </svg>
        </div>

        {/* Real Company & Simulation Overlay Summary */}
        <div className="p-5 bg-white border-t lg:border-t-0 lg:border-l border-[#DBE7F5] flex flex-col justify-between gap-3">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-[#64748B] mb-2">
              Location Intelligence
            </div>
            <div className="space-y-2.5 text-xs">
              <div className="flex justify-between py-1.5 border-b border-slate-100">
                <span className="text-[#64748B]">Company</span>
                <span className="font-semibold text-[#0F172A]">{company?.name || '—'}</span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-100">
                <span className="text-[#64748B]">Stage</span>
                <span className="font-medium">
                  {company?.company_state === 'launched' ? 'Launched' : 'Pre-launch'}
                </span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-100">
                <span className="text-[#64748B]">Sector Mapping</span>
                <span className="font-medium">{company?.sector_id || 'Common Rules'}</span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-100">
                <span className="text-[#64748B]">Modeled Viability</span>
                <span className="font-semibold" style={{ color: markerColor }}>
                  {viability !== null ? `${viability} / 100 (${riskClass || 'Scored'})` : 'Pending simulation'}
                </span>
              </div>
              <div className="flex justify-between py-1.5">
                <span className="text-[#64748B]">Expected Horizon Revenue</span>
                <span className="font-semibold text-[#0F172A]">
                  {simulation ? formatINRCompact(simulation.results.expected_revenue) : '—'}
                </span>
              </div>
            </div>
          </div>
          <div className="text-[11px] text-[#64748B] bg-[#F5F8FD] p-2.5 rounded-xl border border-[#DBE7F5]">
            Map marker reflects the company’s saved setup location and live simulation health status.
          </div>
        </div>
      </div>
    </div>
  );
};
