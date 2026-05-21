'use client';

import { useEffect, useState, useCallback } from 'react';
import { Agent, fetchAgents, fetchAgent } from '@/lib/api';

export function useAgents(networkId?: string) {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const loadAgents = useCallback(async () => {
    try {
      setLoading(true);
      const data = await fetchAgents(networkId);
      setAgents(data.items);
      setError(null);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, [networkId]);

  useEffect(() => {
    loadAgents();
  }, [loadAgents]);

  return {
    agents,
    loading,
    error,
    refresh: loadAgents,
  };
}

export function useAgent(agentId: string) {
  const [agent, setAgent] = useState<Agent | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const loadAgent = useCallback(async () => {
    try {
      setLoading(true);
      const data = await fetchAgent(agentId);
      setAgent(data);
      setError(null);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, [agentId]);

  useEffect(() => {
    loadAgent();
  }, [loadAgent]);

  return {
    agent,
    loading,
    error,
    refresh: loadAgent,
  };
}




