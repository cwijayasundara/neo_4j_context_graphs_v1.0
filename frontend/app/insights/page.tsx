"use client";

import { useState, useCallback } from "react";
import { Box, Flex, SimpleGrid } from "@chakra-ui/react";
import { ChatInterface } from "@/components/ChatInterface";
import { DecisionTracePanel } from "@/components/DecisionTracePanel";
import type { GraphData } from "@/lib/config";

export default function InsightsPage() {
  const [, setGraphData] = useState<GraphData | null>(null);

  const handleGraphUpdate = useCallback((data: GraphData) => {
    setGraphData(data);
  }, []);

  return (
    <SimpleGrid columns={{ base: 1, lg: 2 }} h="calc(100dvh - 56px)">
      <Box borderRight={{ lg: "1px solid" }} borderColor="gray.200" overflow="hidden">
        <ChatInterface onGraphUpdate={handleGraphUpdate} />
      </Box>
      <Box overflow="hidden" display={{ base: "none", lg: "block" }}>
        <DecisionTracePanel />
      </Box>
    </SimpleGrid>
  );
}
