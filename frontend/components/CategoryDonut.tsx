"use client";

import { Box, Heading, Text } from "@chakra-ui/react";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
} from "recharts";
import type { CategoryBreakdown } from "@/lib/types";

const COLORS = [
  "#3b82f6",
  "#22c55e",
  "#f59e0b",
  "#ef4444",
  "#8b5cf6",
  "#06b6d4",
  "#ec4899",
  "#f97316",
  "#14b8a6",
  "#6366f1",
];

interface Props {
  data: CategoryBreakdown[] | undefined;
  isLoading: boolean;
}

export function CategoryDonut({ data, isLoading }: Props) {
  const chartData = (data ?? []).map((d) => ({
    ...d,
    value: Math.abs(d.total),
  }));

  return (
    <Box
      bg="white"
      borderRadius="lg"
      borderWidth="1px"
      borderColor="gray.200"
      p={5}
      opacity={isLoading ? 0.6 : 1}
    >
      <Heading size="sm" mb={1}>
        Spending by Category
      </Heading>
      <Text fontSize="xs" color="gray.500" mb={4}>
        Percentage breakdown
      </Text>

      {chartData.length === 0 ? (
        <Text fontSize="sm" color="gray.400" textAlign="center" py={10}>
          No category data available
        </Text>
      ) : (
        <ResponsiveContainer width="100%" height={280}>
          <PieChart>
            <Pie
              data={chartData}
              dataKey="value"
              nameKey="category"
              cx="50%"
              cy="50%"
              innerRadius={60}
              outerRadius={100}
              paddingAngle={2}
              label={({ name, percent }: { name?: string; percent?: number }) =>
                `${name ?? ""} (${((percent ?? 0) * 100).toFixed(1)}%)`
              }
              labelLine={{ strokeWidth: 1 }}
              fontSize={11}
            >
              {chartData.map((_, index) => (
                <Cell
                  key={`cell-${index}`}
                  fill={COLORS[index % COLORS.length]}
                />
              ))}
            </Pie>
            <Tooltip
              formatter={(value) =>
                new Intl.NumberFormat("en-GB", {
                  style: "currency",
                  currency: "GBP",
                }).format(Number(value))
              }
              contentStyle={{
                borderRadius: "8px",
                border: "1px solid #E2E8F0",
                fontSize: "12px",
              }}
            />
            <Legend wrapperStyle={{ fontSize: "12px" }} />
          </PieChart>
        </ResponsiveContainer>
      )}
    </Box>
  );
}
