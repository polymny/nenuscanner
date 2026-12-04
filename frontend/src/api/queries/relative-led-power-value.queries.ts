import { useQuery } from '@tanstack/react-query';
import type { UseQueryResult } from '@tanstack/react-query';
import type { RelativeLedPowerValueOption } from '@/types/relative-led-power-value.types';
import { client } from '@/lib/client';
import { QUERY_STALE_TIME } from '@/lib/constants';

export const relativeLedPowerValueKeyFactory = {
  base: () => ['relative-led-power-value'],
};

const getRelativeLedPowerValues = async () => {
  const response = await client.get<Array<RelativeLedPowerValueOption>>('/relative-led-power-value');
  return response.data;
};

export const useGetRelativeLedPowerValues = (): UseQueryResult<Array<RelativeLedPowerValueOption>> => {
  return useQuery({
    queryKey: relativeLedPowerValueKeyFactory.base(),
    queryFn: getRelativeLedPowerValues,
    staleTime: QUERY_STALE_TIME,
  });
};
