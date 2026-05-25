"use client";

import { useState, useCallback } from "react";
import { Box, Flex, Spinner } from "@chakra-ui/react";
import dynamic from "next/dynamic";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import type { GraphData } from "@/lib/config";

const ContextGraphView = dynamic(
  () =>
    import("@/components/ContextGraphView").then((mod) => mod.ContextGraphView),
  {
    ssr: false,
    loading: () => (
      <Flex align="center" justify="center" h="100%" color="gray.400">
        <Spinner size="lg" />
      </Flex>
    ),
  },
);

export default function GraphPage() {
  const [graphData, setGraphData] = useState<GraphData | null>(null);

  const handleGraphUpdate = useCallback((data: GraphData) => {
    setGraphData(data);
  }, []);

  return (
    <Box h="calc(100dvh - 56px)" position="relative">
      <ErrorBoundary fallbackMessage="Graph visualization error">
        <ContextGraphView
          externalGraphData={graphData}
          onAskAbout={() => {}}
        />
      </ErrorBoundary>
    </Box>
  );
}
