'use client';

import { useEffect, useState } from 'react';
import { Wrench, Code, Globe, FileText, Database } from 'lucide-react';
import { Tool, fetchTools } from '@/lib/api';

const categoryIcons: Record<string, React.ElementType> = {
  web: Globe,
  file: FileText,
  code: Code,
  data: Database,
  custom: Wrench,
};

export default function ToolsPage() {
  const [tools, setTools] = useState<Tool[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadTools();
  }, []);

  async function loadTools() {
    try {
      const data = await fetchTools();
      setTools(data.items);
    } catch (error) {
      console.error('Failed to load tools:', error);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6 animate-in">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Tools</h1>
        <p className="text-muted-foreground">Available tools for your agents</p>
      </div>

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="h-32 animate-pulse rounded-xl border bg-muted" />
          ))}
        </div>
      ) : tools.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed p-12">
          <Wrench className="h-12 w-12 text-muted-foreground mb-4" />
          <p className="text-muted-foreground">No tools available</p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {tools.map((tool) => {
            const Icon = categoryIcons[tool.category] || Wrench;
            return (
              <div
                key={tool.id}
                className="rounded-xl border bg-card p-6 transition-all hover:border-primary/50"
              >
                <div className="flex items-start gap-4">
                  <div className="rounded-lg bg-primary/10 p-2.5">
                    <Icon className="h-5 w-5 text-primary" />
                  </div>
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <h3 className="font-semibold">{tool.display_name}</h3>
                      {tool.is_builtin && (
                        <span className="rounded bg-blue-500/10 px-2 py-0.5 text-xs text-blue-500">
                          Built-in
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-sm text-muted-foreground">
                      {tool.description}
                    </p>
                    <div className="mt-2 flex items-center gap-2">
                      <span className="rounded bg-muted px-2 py-0.5 text-xs capitalize">
                        {tool.category}
                      </span>
                      <span className={`rounded px-2 py-0.5 text-xs ${
                        tool.is_enabled 
                          ? 'bg-emerald-500/10 text-emerald-500' 
                          : 'bg-muted text-muted-foreground'
                      }`}>
                        {tool.is_enabled ? 'Enabled' : 'Disabled'}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}




