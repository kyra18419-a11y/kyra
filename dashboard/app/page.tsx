'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { Building2, Bot, ListTodo, Activity, Clock, CheckCircle } from 'lucide-react';

interface DashboardStats {
  networks: number;
  agents: number;
  tasks: number;
  completedTasks: number;
  runningTasks: number;
}

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats>({
    networks: 0,
    agents: 0,
    tasks: 0,
    completedTasks: 0,
    runningTasks: 0,
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchStats() {
      try {
        const [networksRes, agentsRes, tasksRes] = await Promise.all([
          fetch('/api/v1/networks'),
          fetch('/api/v1/agents'),
          fetch('/api/v1/tasks'),
        ]);

        const networks = await networksRes.json();
        const agents = await agentsRes.json();
        const tasks = await tasksRes.json();

        const completedTasks = tasks.items?.filter(
          (t: any) => t.status === 'completed'
        ).length || 0;
        const runningTasks = tasks.items?.filter(
          (t: any) => t.status === 'running'
        ).length || 0;

        setStats({
          networks: networks.total || 0,
          agents: agents.total || 0,
          tasks: tasks.total || 0,
          completedTasks,
          runningTasks,
        });
      } catch (error) {
        console.error('Failed to fetch stats:', error);
      } finally {
        setLoading(false);
      }
    }

    fetchStats();
  }, []);

  const statCards = [
    {
      title: 'Networks',
      value: stats.networks,
      icon: Building2,
      href: '/networks',
      color: 'text-blue-500',
    },
    {
      title: 'Agents',
      value: stats.agents,
      icon: Bot,
      href: '/agents',
      color: 'text-purple-500',
    },
    {
      title: 'Total Tasks',
      value: stats.tasks,
      icon: ListTodo,
      href: '/tasks',
      color: 'text-amber-500',
    },
    {
      title: 'Running',
      value: stats.runningTasks,
      icon: Activity,
      href: '/tasks?status=running',
      color: 'text-orange-500',
    },
    {
      title: 'Completed',
      value: stats.completedTasks,
      icon: CheckCircle,
      href: '/tasks?status=completed',
      color: 'text-emerald-500',
    },
  ];

  return (
    <div className="space-y-8 animate-in">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
        <p className="text-muted-foreground mt-2">
          Welcome to Kyra Network - Your AI Agent Platform
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
        {statCards.map((stat) => (
          <Link
            key={stat.title}
            href={stat.href}
            className="group rounded-xl border bg-card p-6 transition-all hover:border-primary/50 hover:shadow-lg"
          >
            <div className="flex items-center gap-4">
              <div className={`rounded-lg bg-muted p-3 ${stat.color}`}>
                <stat.icon className="h-5 w-5" />
              </div>
              <div>
                <p className="text-sm text-muted-foreground">{stat.title}</p>
                <p className="text-2xl font-bold">
                  {loading ? (
                    <span className="inline-block h-8 w-12 animate-pulse rounded bg-muted" />
                  ) : (
                    stat.value
                  )}
                </p>
              </div>
            </div>
          </Link>
        ))}
      </div>

      {/* Quick Actions */}
      <div className="rounded-xl border bg-card p-6">
        <h2 className="text-xl font-semibold mb-4">Quick Start</h2>
        <div className="grid gap-4 md:grid-cols-3">
          <Link
            href="/networks"
            className="flex items-center gap-3 rounded-lg border p-4 transition-all hover:border-primary/50 hover:bg-muted/50"
          >
            <Building2 className="h-8 w-8 text-blue-500" />
            <div>
              <p className="font-medium">Create Network</p>
              <p className="text-sm text-muted-foreground">
                Set up a new workspace
              </p>
            </div>
          </Link>
          <Link
            href="/agents"
            className="flex items-center gap-3 rounded-lg border p-4 transition-all hover:border-primary/50 hover:bg-muted/50"
          >
            <Bot className="h-8 w-8 text-purple-500" />
            <div>
              <p className="font-medium">Add Agent</p>
              <p className="text-sm text-muted-foreground">
                Create an AI agent
              </p>
            </div>
          </Link>
          <Link
            href="/tasks"
            className="flex items-center gap-3 rounded-lg border p-4 transition-all hover:border-primary/50 hover:bg-muted/50"
          >
            <ListTodo className="h-8 w-8 text-amber-500" />
            <div>
              <p className="font-medium">New Task</p>
              <p className="text-sm text-muted-foreground">
                Assign a task to agents
              </p>
            </div>
          </Link>
        </div>
      </div>

      {/* Getting Started */}
      <div className="rounded-xl border bg-gradient-to-br from-primary/10 to-primary/5 p-6">
        <h2 className="text-xl font-semibold mb-2">Getting Started</h2>
        <p className="text-muted-foreground mb-4">
          New to Kyra Network? Here's how to get started:
        </p>
        <ol className="list-decimal list-inside space-y-2 text-sm text-muted-foreground">
          <li>Create an <strong>Network</strong> - a workspace for your agents</li>
          <li>Add <strong>Agents</strong> with specific roles and LLM models</li>
          <li>Create <strong>Tasks</strong> and let your agents work on them</li>
          <li>Monitor progress in real-time with live updates</li>
        </ol>
      </div>
    </div>
  );
}




