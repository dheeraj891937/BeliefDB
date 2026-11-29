(define (domain blocksworld-c2)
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
    :effect (and (not (ontable ?b ?t)) (not (handempty ?c)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action pick-up-heavy-capable-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (not (flagged ?t)) (heavy-capable ?c))
    :effect (and (not (ontable ?b ?t)) (not (handempty ?c)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (holding ?c ?b)) (ontable ?b ?t) (handempty ?c))
  )

  (:action put-down-heavy-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (heavy ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (holding ?c ?b)) (ontable ?b ?t) (handempty ?c) (table-full ?t))
  )

  (:action unstack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (on ?b ?under) (clear ?b) (handempty ?c) (not (heavy ?b)))
    :effect (and (not (on ?b ?under)) (not (handempty ?c)) (holding ?c ?b) (clear ?under))
  )

  (:action unstack-heavy-capable
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (on ?b ?under) (clear ?b) (handempty ?c) (heavy-capable ?c))
    :effect (and (not (on ?b ?under)) (not (handempty ?c)) (holding ?c ?b) (clear ?under))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (not (holding ?c ?b)) (not (clear ?under)) (on ?b ?under) (handempty ?c) (clear ?b))
  )
)
