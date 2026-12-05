import { Construction } from "lucide-react";

import { EmptyState } from "@/components/common/States";

/** Stand-in for screens built in later phases. */
export function PlaceholderPage({ title, description }: { title: string; description: string }) {
  return (
    <EmptyState icon={Construction} title={title}>
      {description}
    </EmptyState>
  );
}
