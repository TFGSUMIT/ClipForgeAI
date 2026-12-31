import { HTMLAttributes, forwardRef } from 'react';
import clsx from 'clsx';

interface SkeletonProps extends HTMLAttributes<HTMLDivElement> {
  variant?: 'text' | 'circular' | 'rectangular';
  width?: string | number;
  height?: string | number;
}

export const Skeleton = forwardRef<HTMLDivElement, SkeletonProps>(
  ({ className, variant = 'text', width, height, ...props }, ref) => {
    const variantClasses = {
      text: 'h-4',
      circular: 'rounded-full',
      rectangular: 'rounded-lg',
    };

    return (
      <div
        ref={ref}
        className={clsx(
          'skeleton bg-background-tertiary animate-pulse',
          variantClasses[variant],
          className
        )}
        style={{ width, height }}
        {...props}
      />
    );
  }
);

Skeleton.displayName = 'Skeleton';

export function SkeletonCard() {
  return (
    <div className="skeleton-card card">
      <Skeleton variant="rectangular" className="h-32 w-full mb-4" />
      <Skeleton variant="text" className="w-3/4" />
      <Skeleton variant="text" className="w-1/2 mt-2" />
      <Skeleton variant="text" className="w-1/3 mt-4" />
    </div>
  );
}

export function SkeletonVideoCard() {
  return (
    <div className="skeleton-card card overflow-hidden">
      <Skeleton variant="rectangular" className="aspect-video w-full" />
      <div className="p-4 space-y-3">
        <Skeleton variant="text" className="w-3/4" />
        <Skeleton variant="text" className="w-1/2" />
        <div className="flex gap-2">
          <Skeleton variant="circular" className="w-20 h-6" />
          <Skeleton variant="circular" className="w-20 h-6" />
        </div>
      </div>
    </div>
  );
}

export function SkeletonTable({ rows = 5 }: { rows?: number }) {
  return (
    <div className="table-container">
      <table className="table">
        <thead>
          <tr>
            <th><Skeleton variant="text" className="w-full" /></th>
            <th><Skeleton variant="text" className="w-full" /></th>
            <th><Skeleton variant="text" className="w-full" /></th>
            <th><Skeleton variant="text" className="w-full" /></th>
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: rows }).map((_, i) => (
            <tr key={i}>
              <td><Skeleton variant="text" className="w-full" /></td>
              <td><Skeleton variant="text" className="w-full" /></td>
              <td><Skeleton variant="text" className="w-full" /></td>
              <td><Skeleton variant="text" className="w-full" /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}