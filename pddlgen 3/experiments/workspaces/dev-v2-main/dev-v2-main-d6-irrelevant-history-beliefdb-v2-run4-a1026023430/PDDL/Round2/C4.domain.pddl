(define (domain crane-blocks-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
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

  (:action pick-up-light-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action pick-up-light-from-block
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under) (holding ?c ?b))
  )

  (:action pick-up-heavy-from-block
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under) (holding ?c ?b))
  )

  (:action put-down-light-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (heavy ?b)) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t) (not (holding ?c ?b)))
  )

  (:action put-down-heavy-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t) (not (holding ?c ?b)))
  )

  (:action stack-light-on-block
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (not (heavy ?b)) (clear ?under) (not (sealed ?b)) (not (marked ?under)))
    :effect (and (handempty ?c) (clear ?b) (on ?b ?under) (not (clear ?under)) (not (holding ?c ?b)))
  )

  (:action stack-heavy-on-block
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (heavy ?b) (heavy-capable ?c) (clear ?under) (not (sealed ?b)) (not (marked ?under)))
    :effect (and (handempty ?c) (clear ?b) (on ?b ?under) (not (clear ?under)) (not (holding ?c ?b)))
  )
)
