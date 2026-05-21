'use client';

import { useEffect, useState, useCallback } from 'react';
import { Task, fetchTasks, fetchTask } from '@/lib/api';
import { useWebSocket } from './use-websocket';

export function useTasks(params?: { networkId?: string; status?: string }) {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);
  const { lastMessage } = useWebSocket();

  const loadTasks = useCallback(async () => {
    try {
      setLoading(true);
      const data = await fetchTasks({
        networkId: params?.networkId,
        status: params?.status,
      });
      setTasks(data.items);
      setError(null);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, [params?.networkId, params?.status]);

  useEffect(() => {
    loadTasks();
  }, [loadTasks]);

  // Handle real-time updates
  useEffect(() => {
    if (lastMessage?.type === 'task_update') {
      const taskId = lastMessage.task_id;
      if (taskId) {
        // Update the task in the list
        setTasks((prevTasks) =>
          prevTasks.map((task) =>
            task.id === taskId
              ? { ...task, ...lastMessage.data }
              : task
          )
        );
      }
    }
  }, [lastMessage]);

  return {
    tasks,
    loading,
    error,
    refresh: loadTasks,
  };
}

export function useTask(taskId: string) {
  const [task, setTask] = useState<Task | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);
  const { lastMessage, subscribeToTask } = useWebSocket();

  const loadTask = useCallback(async () => {
    try {
      setLoading(true);
      const data = await fetchTask(taskId);
      setTask(data);
      setError(null);
    } catch (err) {
      setError(err as Error);
    } finally {
      setLoading(false);
    }
  }, [taskId]);

  useEffect(() => {
    loadTask();
    subscribeToTask(taskId);
  }, [loadTask, subscribeToTask, taskId]);

  // Handle real-time updates
  useEffect(() => {
    if (lastMessage?.type === 'task_update' && lastMessage.task_id === taskId) {
      setTask((prev) => (prev ? { ...prev, ...lastMessage.data } : prev));
    }
  }, [lastMessage, taskId]);

  return {
    task,
    loading,
    error,
    refresh: loadTask,
  };
}




