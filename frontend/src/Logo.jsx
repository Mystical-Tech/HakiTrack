// An original scales-of-justice mark, drawn here so it needs no image file.
export default function Logo({ size = 30 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" fill="none" stroke="#d4a64a" strokeWidth="2.6"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M24 7v31M15 40h18M10 14h28" />
      <circle cx="24" cy="7" r="2.2" fill="#d4a64a" />
      <path d="M10 14 4 28h12L10 14zM38 14l-6 14h12L38 14z" />
      <path d="M4 28c0 4 3 6 6 6s6-2 6-6M32 28c0 4 3 6 6 6s6-2 6-6" />
    </svg>
  );
}
