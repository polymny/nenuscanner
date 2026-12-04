import { useQuery } from '@tanstack/react-query';
import type { UseQueryResult } from '@tanstack/react-query';
import type { RigState } from '@/types/rig.types';
import { client } from '@/lib/client';

// Polled: LEDs and plate also change outside this page (acquisitions, inspect mode).
const RIG_STATE_REFETCH_INTERVAL = 1000;

export const rigKeyFactory = {
  base: () => ['rig'] as const,
  state: () => [...rigKeyFactory.base(), 'state'] as const,
};

const getRigState = async () => {
  const response = await client.get<RigState>('/rig/state');
  return response.data;
};

export const useGetRigState = (): UseQueryResult<RigState> => {
  return useQuery({
    queryKey: rigKeyFactory.state(),
    queryFn: getRigState,
    refetchInterval: RIG_STATE_REFETCH_INTERVAL,
  });
};

/** True while an acquisition drives the rig: nothing else may touch it. */
export const useIsAcquisitionRunning = (): boolean => {
  const { data } = useGetRigState();
  return (data?.runningAcquisitionId ?? null) !== null;
};
