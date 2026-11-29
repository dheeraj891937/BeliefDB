(define (domain crane-blocksworld-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?b - block)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)) (not (heavy ?b)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (ontable ?b ?t) (clear ?b) (table-full ?t))
  )

  (:action put-down-heavy-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (ontable ?b ?t) (clear ?b) (table-full ?t))
  )

  (:action unstack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (clear ?b) (on ?b ?under) (handempty ?c) (not (heavy ?b)))
    :effect (and (not (on ?b ?under)) (not (clear ?b)) (clear ?under) (not (handempty ?c)) (holding ?c ?b))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (clear ?b) (on ?b ?under) (handempty ?c) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (on ?b ?under)) (not (clear ?b)) (clear ?under) (not (handempty ?c)) (holding ?c ?b))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)) (not (heavy ?b)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (on ?b ?under) (clear ?b) (not (clear ?under)))
  )

  (:action stack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (on ?b ?under) (clear ?b) (not (clear ?under)))
  )
)
