'use client';

import { useState, useRef, useEffect } from 'react';
import { cn } from '@/lib/utils';
import { MoreHorizontal, Eye, UserPlus, Flag, ExternalLink } from 'lucide-react';
import Link from 'next/link';

interface QuickActionsProps {
  ticketId: number;
  onAssign?: () => void;
  onChangePriority?: () => void;
  className?: string;
}

export function QuickActions({
  ticketId,
  onAssign,
  onChangePriority,
  className,
}: QuickActionsProps) {
  const [isOpen, setIsOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleAction = (action: () => void) => (e: React.MouseEvent) => {
    e.stopPropagation();
    setIsOpen(false);
    action();
  };

  return (
    <div className={cn('relative', className)} ref={menuRef}>
      <button
        onClick={(e) => {
          e.stopPropagation();
          setIsOpen(!isOpen);
        }}
        className="p-1.5 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
        aria-label="Quick actions"
      >
        <MoreHorizontal className="w-5 h-5" />
      </button>

      {isOpen && (
        <div className="absolute right-0 top-full mt-1 w-48 bg-white rounded-lg shadow-lg border border-gray-200 py-1 z-50">
          <Link
            href={`/tickets/${ticketId}`}
            className="flex items-center gap-2 px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 transition-colors"
            onClick={(e) => e.stopPropagation()}
          >
            <Eye className="w-4 h-4" />
            View Details
          </Link>
          <Link
            href={`/tickets/${ticketId}`}
            target="_blank"
            className="flex items-center gap-2 px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 transition-colors"
            onClick={(e) => e.stopPropagation()}
          >
            <ExternalLink className="w-4 h-4" />
            Open in New Tab
          </Link>
          <hr className="my-1 border-gray-100" />
          {onAssign && (
            <button
              onClick={handleAction(onAssign)}
              className="flex items-center gap-2 px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 transition-colors w-full text-left"
            >
              <UserPlus className="w-4 h-4" />
              Assign Team
            </button>
          )}
          {onChangePriority && (
            <button
              onClick={handleAction(onChangePriority)}
              className="flex items-center gap-2 px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 transition-colors w-full text-left"
            >
              <Flag className="w-4 h-4" />
              Change Priority
            </button>
          )}
        </div>
      )}
    </div>
  );
}

interface ViewButtonProps {
  ticketId: number;
  className?: string;
}

export function ViewButton({ ticketId, className }: ViewButtonProps) {
  return (
    <Link
      href={`/tickets/${ticketId}`}
      className={cn(
        'inline-flex items-center gap-1 px-3 py-1.5 text-sm font-medium',
        'text-blue-600 hover:text-blue-700 hover:bg-blue-50 rounded-lg transition-colors',
        className
      )}
      onClick={(e) => e.stopPropagation()}
    >
      <Eye className="w-4 h-4" />
      View
    </Link>
  );
}
