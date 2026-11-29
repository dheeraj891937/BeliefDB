(define (domain blocksworld-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?x - object)
    (heavy ?x - object)
    (heavy-capable ?x - object)
    (marked ?x - object)
    (on ?x1 - block ?x2 - block)
    (ontable ?x1 - block ?x2 - table)
    (sealed ?x1 - object)
    (table-full ?x1 - object)
    (holding ?c - crane ?b - block)
  )

  (:action move-block-table-to-table
    :parameters (?c - crane ?b - block ?from - table ?to - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?from) (not (flagged ?from)) (not (flagged ?to)) (not (table-full ?to)) (not (heavy ?b)))
    :effect (and (not (ontable ?b ?from)) (ontable ?b ?to))
  )

  (:action move-heavy-table-to-table
    :parameters (?c - crane ?b - block ?from - table ?to - table)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b) (ontable ?b ?from) (not (flagged ?from)) (not (flagged ?to)) (not (table-full ?to)) (heavy ?b))
    :effect (and (not (ontable ?b ?from)) (ontable ?b ?to))
  )

  (:action move-block-table-to-stack
    :parameters (?c - crane ?b1 - block ?from - table ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (ontable ?b1 ?from) (not (flagged ?from)) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)) (not (heavy ?b1)))
    :effect (and (not (ontable ?b1 ?from)) (on ?b1 ?b2) (not (clear ?b2)))
  )

  (:action move-block-stack-to-table
    :parameters (?c - crane ?b1 - block ?b2 - block ?to - table)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (flagged ?to)) (not (table-full ?to)) (not (heavy ?b1)))
    :effect (and (not (on ?b1 ?b2)) (clear ?b2) (ontable ?b1 ?to))
  )
)
