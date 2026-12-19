import { cn } from "@/lib/utils";

export function Table({ className, ...props }) {
  return (
    <div className="relative w-full overflow-auto">
      <table className={cn("w-full caption-bottom text-sm", className)} {...props} />
    </div>
  );
}

export function THead({ className, ...props }) {
  return <thead className={cn("[&_th]:h-10 [&_th]:px-3 [&_th]:text-left [&_th]:font-medium [&_th]:text-muted-foreground", className)} {...props} />;
}

export function TBody({ className, ...props }) {
  return <tbody className={cn("[&_td]:px-3 [&_td]:py-2 [&_tr]:border-b [&_tr]:border-border", className)} {...props} />;
}

export function TR({ className, ...props }) {
  return <tr className={cn("hover:bg-muted/50", className)} {...props} />;
}

export function TH({ className, ...props }) {
  return <th className={cn("whitespace-nowrap", className)} {...props} />;
}

export function TD({ className, ...props }) {
  return <td className={cn("align-middle", className)} {...props} />;
}
