interface SpinnerProps {
  className?: string;
  size?: 'sm' | 'md' | 'lg';
}

const sizeClasses = { sm: 'w-4 h-4', md: 'w-6 h-6', lg: 'w-10 h-10' };

export function Spinner({ className = '', size = 'md' }: SpinnerProps) {
  return (
    <div
      className={`${sizeClasses[size]} border-2 border-gray-200 border-t-primary-600 rounded-full animate-spin ${className}`}
    />
  );
}
