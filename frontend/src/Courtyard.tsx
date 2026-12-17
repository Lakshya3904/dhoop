import { useId } from 'react'
import type { Frame, Scenario } from './api'

type Props = { scenario: Scenario; frame: Frame; selected: string; onSelect: (id: string) => void }
export default function Courtyard({ scenario, frame, selected, onSelect }: Props) {
  const clip = useId(), pattern = useId()
  const { width, depth, obstacles, seats } = scenario.courtyard
  const scale = Math.min(630 / width, 390 / depth)
  const w = width * scale, h = depth * scale
  const x = (n: number) => n * scale + 26
  const y = (n: number) => (depth - n) * scale + 26
  const lit = new Set(frame.sunlit_seats)
  return <svg className="courtyard" viewBox={`0 0 ${w + 52} ${h + 55}`} role="group" aria-label="Interactive courtyard plan, north is up">
    <defs>
      <clipPath id={clip}><rect x={26} y={26} width={w} height={h} /></clipPath>
      <pattern id={pattern} width="18" height="18" patternUnits="userSpaceOnUse"><path d="M18 0H0V18" fill="none" stroke="#34372d" strokeOpacity=".12" /></pattern>
    </defs>
    <rect x={26} y={26} width={w} height={h} fill={frame.daylight ? '#dfc77f' : '#48535a'} />
    <g clipPath={`url(#${clip})`}>
      <rect x={26} y={26} width={w} height={h} fill={`url(#${pattern})`} />
      {frame.shadows.map((polygon, i) => <polygon key={i} points={polygon.map(([a,b]) => `${x(a)},${y(b)}`).join(' ')} fill="#48535a" />)}
      {obstacles.map(b => <g key={b.id}>
        <rect x={x(b.x)} y={y(b.y+b.depth)} width={b.width*scale} height={b.depth*scale} fill="#282d2a" stroke="#858f82" strokeWidth="1.2" />
        {b.width * scale > 105 && b.depth * scale > 22 && <text x={x(b.x+b.width/2)} y={y(b.y+b.depth/2)} textAnchor="middle" dominantBaseline="middle" fill="#e9e8df" fontSize="11">{b.name}</text>}
      </g>)}
    </g>
    <rect x={26} y={26} width={w} height={h} fill="none" stroke="#899389" strokeWidth="1.2" />
    {seats.map(seat => <g key={seat.id} className="map-seat" tabIndex={0} role="button" aria-pressed={selected === seat.id} aria-label={`${seat.id}, ${seat.accessible ? 'accessible, ' : ''}${seat.available ? (lit.has(seat.id) ? 'sunlit' : 'shaded') : 'closed'}`} onClick={() => onSelect(seat.id)} onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') {e.preventDefault(); onSelect(seat.id)} }}>
      <title>{seat.id} · {seat.walking_distance} m · {seat.accessible ? 'Accessible' : 'Standard'}</title>
      {selected === seat.id && <circle cx={x(seat.x)} cy={y(seat.y)} r="16" fill="none" stroke="#fff4cd" strokeWidth="2.5" strokeDasharray="3 2" />}
      <circle cx={x(seat.x)} cy={y(seat.y)} r="11" fill={!seat.available ? '#e8ada0' : lit.has(seat.id) ? '#fff1be' : '#a8b4b9'} stroke={seat.accessible ? '#9bd0ac' : '#32392f'} strokeWidth={seat.accessible ? 3.2 : 1.5} />
      {!seat.available ? <path d={`M${x(seat.x)-4} ${y(seat.y)-4}l8 8m0 -8l-8 8`} stroke="#702e22" strokeWidth="2" /> : <text x={x(seat.x)} y={y(seat.y)+3.5} fontSize="9" fontWeight="700" textAnchor="middle" fill="#21271f">{seat.id.replace(/^S0?/, '')}</text>}
    </g>)}
    <text x={26} y={17} fontSize="10" fill="#afb5aa">{width} × {depth} metres</text>
    <path d={`M${w+15} 20v-14m-4 5 4-5 4 5`} stroke="#afb5aa" fill="none" strokeWidth="1.5" />
    <text x={w+24} y={14} fontSize="10" fill="#afb5aa">N</text>
    <path d={`M26 ${h+39}h${Math.min(5,width)*scale}`} stroke="#afb5aa" strokeWidth="2" />
    <text x={26+Math.min(5,width)*scale+6} y={h+43} fontSize="10" fill="#afb5aa">{Math.min(5,width)} m</text>
  </svg>
}
