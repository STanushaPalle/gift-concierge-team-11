export default function Spark({ size = 24, color = "#ffc220" }) {
  return (
    <span className="spark">
      <svg width={size} height={size} viewBox="0 0 32 32" fill={color} aria-hidden="true">
        <circle cx="16" cy="16" r="3.2" />
        <rect x="14.7" y="1" width="2.6" height="8.5" rx="1.3" />
        <rect x="14.7" y="22.5" width="2.6" height="8.5" rx="1.3" />
        <rect x="22.5" y="14.7" width="8.5" height="2.6" rx="1.3" />
        <rect x="1" y="14.7" width="8.5" height="2.6" rx="1.3" />
        <rect x="5.3" y="6.7" width="2.6" height="8.5" rx="1.3" transform="rotate(-45 6.6 10.9)" />
        <rect x="24.1" y="16.8" width="2.6" height="8.5" rx="1.3" transform="rotate(-45 25.4 21)" />
        <rect x="24.1" y="6.7" width="2.6" height="8.5" rx="1.3" transform="rotate(45 25.4 10.9)" />
        <rect x="5.3" y="16.8" width="2.6" height="8.5" rx="1.3" transform="rotate(45 6.6 21)" />
      </svg>
    </span>
  );
}
